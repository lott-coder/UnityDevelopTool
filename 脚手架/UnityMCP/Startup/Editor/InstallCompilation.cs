using System;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.Compilation;
using UnityEditor.PackageManager;
using UnityEditor.PackageManager.Requests;
using UnityEngine;

namespace UnityDevelopTool.Editor
{
    public static class InstallCompilation
    {
        private const string Key = "UnityDevelopTool.InstallCompile.";
        private static readonly string Project = Path.GetFullPath(Path.Combine(Application.dataPath, ".."));
        private static readonly string DirectoryPath = Path.Combine(Project, ".unity-tools", "compile");
        private static ListRequest packages;
        private static double nextPoll;

        [Serializable]
        private sealed class Result
        {
            public string token, project, unity, detail;
            public bool passed;
        }

        [InitializeOnLoadMethod]
        private static void Initialize()
        {
            if (Application.isBatchMode) return;
            EditorApplication.update += Poll;
            CompilationPipeline.assemblyCompilationFinished += (assembly, messages) =>
            {
                if (Stage != "compiling") return;
                foreach (var message in messages)
                    if (message.type == CompilerMessageType.Error)
                    {
                        SessionState.SetString(Key + "error", message.message);
                        break;
                    }
            };
            CompilationPipeline.compilationFinished += context =>
            {
                if (Stage == "compiling") Stage = "finished";
            };
        }

        private static string Stage
        {
            get { return SessionState.GetString(Key + "stage", ""); }
            set { SessionState.SetString(Key + "stage", value); }
        }

        private static string ReadRequest()
        {
            var path = Path.Combine(DirectoryPath, "request");
            if (!File.Exists(path)) return null;
            var token = File.ReadAllText(path).Trim();
            return Guid.TryParseExact(token, "N", out _) ? token : null;
        }

        private static void Poll()
        {
            if (EditorApplication.timeSinceStartup < nextPoll) return;
            nextPoll = EditorApplication.timeSinceStartup + 1;
            string token = null;
            try
            {
                token = ReadRequest();
                if (token == null || File.Exists(Path.Combine(DirectoryPath, token + ".json"))) return;
                if (EditorApplication.isCompiling || EditorApplication.isUpdating) return;
                if (EditorApplication.isPlayingOrWillChangePlaymode)
                    throw new InvalidOperationException("The target Editor is in Play mode. Rerun the installer in Edit mode.");
                if (SessionState.GetString(Key + "token", "") != token)
                {
                    SessionState.SetString(Key + "token", token);
                    SessionState.EraseString(Key + "error");
                    Stage = "resolving";
                    packages = null;
                    Client.Resolve();
                }
                if (Stage == "resolving")
                {
                    // UPM serializes requests. Wait for resolution before requesting the project compile.
                    if (packages == null) packages = Client.List(true, true);
                    if (!packages.IsCompleted) return;
                    if (packages.Status == StatusCode.Failure) throw new InvalidOperationException(packages.Error.message);
                    AssetDatabase.Refresh();
                    Stage = "compiling";
                    CompilationPipeline.RequestScriptCompilation();
                }
                else if (Stage == "finished")
                {
                    var error = SessionState.GetString(Key + "error", "");
                    if (error.Length != 0) throw new InvalidOperationException(error);
                    WriteResult(token, true, LoadedPlugins());
                }
            }
            catch (IOException) { /* The installer may be publishing or retiring a request. Retry on the next tick. */ }
            catch (Exception ex)
            {
                if (token != null) WriteResult(token, false, ex.Message);
            }
        }

        private static string LoadedPlugins()
        {
            if (EditorUtility.scriptCompilationFailed)
                throw new InvalidOperationException("Target project scripts failed to compile. See the Unity Console.");
            var mcp = UnityEditor.PackageManager.PackageInfo.FindForAssembly(typeof(MCPForUnity.Editor.Services.MCPServiceLocator).Assembly);
            var startup = UnityEditor.PackageManager.PackageInfo.FindForAssembly(typeof(McpStartup).Assembly);
            var assemblies = AppDomain.CurrentDomain.GetAssemblies();
            var manager = assemblies.Select(a => a.GetType("ParrelSync.ClonesManager", false)).FirstOrDefault(t => t != null);
            if (mcp == null || mcp.name != "com.coplaydev.unity-mcp" ||
                startup == null || startup.name != "com.unitydeveloptool.mcp-startup" ||
                !assemblies.Any(a => a.GetName().Name == "MCPForUnity.Runtime") || manager == null ||
                manager.GetMethod("CreateCloneFromCurrent", Type.EmptyTypes) == null ||
                manager.GetMethod("GetCloneProjectsPath", Type.EmptyTypes) == null)
                throw new InvalidOperationException("The target Editor has not loaded all three required plugins.");
            var parrel = UnityEditor.PackageManager.PackageInfo.FindForAssembly(manager.Assembly);
            var detail = mcp.name + "@" + mcp.version + ", " + startup.name + "@" + startup.version + ", " +
                (parrel == null ? "ParrelSync (Assets)" : parrel.name + "@" + parrel.version);
            if (Application.unityVersion.StartsWith("2021.3.", StringComparison.Ordinal))
            {
                var pipelineAssembly = assemblies.FirstOrDefault(a => a.GetName().Name == "Unity.Pipeline.Editor");
                var pipeline = pipelineAssembly == null ? null : UnityEditor.PackageManager.PackageInfo.FindForAssembly(pipelineAssembly);
                if (pipeline == null || pipeline.name != "com.unity.pipeline")
                    throw new InvalidOperationException("The target Editor has not loaded com.unity.pipeline.");
                detail += ", " + pipeline.name + "@" + pipeline.version;
            }
            return detail;
        }

        private static void WriteResult(string token, bool passed, string detail)
        {
            var result = new Result { token = token, project = Project, unity = Application.unityVersion,
                passed = passed, detail = detail };
            var path = Path.Combine(DirectoryPath, token + ".json");
            File.WriteAllText(path + ".tmp", JsonUtility.ToJson(result));
            File.Move(path + ".tmp", path);
        }

        // Unity runs -executeMethod after importing packages and compiling the target project.
        public static void VerifyBatch()
        {
            var token = ReadRequest();
            if (token == null) throw new InvalidOperationException("Missing installer compile request.");
            try { WriteResult(token, true, LoadedPlugins()); }
            catch (Exception ex)
            {
                WriteResult(token, false, ex.Message);
                throw;
            }
        }
    }
}
