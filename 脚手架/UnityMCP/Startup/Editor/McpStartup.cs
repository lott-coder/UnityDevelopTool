using System;
using System.IO;
using System.Threading.Tasks;
using MCPForUnity.Editor.Helpers;
using MCPForUnity.Editor.Services;
using UnityEditor;
using UnityEngine;

namespace UnityDevelopTool.Editor
{
    internal static class McpStartup
    {
        private const string Connected = "UnityDevelopTool.McpStartup.Connected";
        private const string Launched = "UnityDevelopTool.McpStartup.Launched";

        [InitializeOnLoadMethod]
        private static void Initialize()
        {
            if (Application.isBatchMode && string.IsNullOrWhiteSpace(Environment.GetEnvironmentVariable("UNITY_MCP_ALLOW_BATCH")))
                return;

            var pathFile = Path.Combine(Application.dataPath, "../.unity-tools/mcp-uv-path.txt");
            if (File.Exists(pathFile))
            {
                var bin = File.ReadAllText(pathFile).Trim();
                var path = Environment.GetEnvironmentVariable("PATH") ?? "";
                if (Directory.Exists(bin) && Array.IndexOf(path.Split(Path.PathSeparator), bin) < 0)
                    Environment.SetEnvironmentVariable("PATH", bin + Path.PathSeparator + path);
            }

            // When enabled, upstream already owns launch, reconnect and reload recovery.
            if (!SessionState.GetBool(Connected, false) && !EditorPrefs.GetBool("MCPForUnity.AutoStartOnLoad", false))
                EditorApplication.update += WhenReady;
        }

        private static async void WhenReady()
        {
            if (EditorApplication.isCompiling || EditorApplication.isUpdating)
                return;
            EditorApplication.update -= WhenReady;
            try
            {
                var bridge = MCPServiceLocator.Bridge;
                var server = MCPServiceLocator.Server;
                if (!bridge.IsRunning)
                {
                    if (!EditorConfigurationCache.Instance.UseHttpTransport || HttpEndpointUtility.IsRemoteScope())
                        throw new InvalidOperationException("Select HTTP Local in Window > MCP for Unity to use local startup.");
                    var endpoint = new Uri(HttpEndpointUtility.GetLocalBaseUrl());
                    if (!endpoint.IsLoopback)
                        throw new InvalidOperationException("Local startup requires a loopback HTTP address.");
                    if (!server.IsLocalHttpServerReachable() && !SessionState.GetBool(Launched, false))
                    {
                        if (!server.StartLocalHttpServer(quiet: true))
                            throw new InvalidOperationException("Could not start the local MCP server. Check the Unity Console.");
                        SessionState.SetBool(Launched, true);
                    }
                    double deadline = EditorApplication.timeSinceStartup + 300;
                    while (!server.IsLocalHttpServerReachable())
                    {
                        if (EditorApplication.timeSinceStartup >= deadline)
                            throw new TimeoutException("Local MCP server did not become reachable at " + endpoint);
                        await Task.Delay(500);
                    }
                    if (!await bridge.StartAsync())
                        throw new InvalidOperationException("Could not connect this Editor to " + endpoint);
                }
                SessionState.SetBool(Connected, true);
                Debug.Log("[UnityDevelopTool] Unity MCP connected.");
            }
            catch (Exception error)
            {
                Debug.LogError("[UnityDevelopTool] " + error.Message);
            }
            finally
            {
                SessionState.EraseBool(Launched);
            }
        }
    }
}
