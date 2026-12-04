using System;
using System.Collections.Generic;
using System.Reflection;
using UnityEditor;
using UnityEngine;
using Object = UnityEngine.Object;

namespace UnityDevelopTool.PrefabAudit.Editor {
    internal static class PrefabAuditMenu {
        private const string MenuPath = "Tools/Unity Develop Tool/Audit Selected Prefabs";

        [MenuItem(MenuPath)]
        private static void AuditSelected() {
            var paths = GetSelectedPrefabPaths();
            var requiredFields = new Dictionary<Type, List<FieldInfo>>();
            int nodes = 0;
            int issues = 0;
            int errors = 0;
            foreach (string path in paths) {
                try {
                    var root = AssetDatabase.LoadAssetAtPath<GameObject>(path);
                    if (root == null) throw new InvalidOperationException("无法读取 Prefab 根对象。");
                    foreach (var node in root.GetComponentsInChildren<Transform>(true)) {
                        nodes++;
                        int missing = GameObjectUtility.GetMonoBehavioursWithMissingScriptCount(node.gameObject);
                        if (missing > 0) {
                            issues += missing;
                            Report(path, root.transform, node, $"发现 {missing} 个 Missing Script 组件槽。");
                        }
                        foreach (var component in node.GetComponents<MonoBehaviour>()) {
                            if (component == null) continue;
                            var type = component.GetType();
                            if (!requiredFields.TryGetValue(type, out var fields)) {
                                fields = FindRequiredFields(type);
                                requiredFields.Add(type, fields);
                            }
                            if (fields.Count == 0) continue;
                            using (var view = new SerializedObject(component)) {
                                foreach (var field in fields) {
                                    var property = view.FindProperty(field.Name);
                                    string problem;
                                    if (!typeof(Object).IsAssignableFrom(field.FieldType) || property == null ||
                                        property.propertyType != SerializedPropertyType.ObjectReference) {
                                        problem = "标注不受支持，请使用可序列化的顶层 Unity 对象引用字段";
                                    } else if (property.objectReferenceValue == null) {
                                        problem = "必填对象引用为空或已丢失";
                                    } else {
                                        continue;
                                    }
                                    issues++;
                                    Report(path, root.transform, node, $"{type.FullName}.{field.Name}：{problem}。");
                                }
                            }
                        }
                    }
                } catch (Exception error) {
                    errors++;
                    Debug.LogError($"[Prefab Audit] {path} 检查未完成。{error}");
                }
            }
            Debug.Log($"[Prefab Audit] 扫描范围内共 {paths.Count} 个 Prefab，已访问 {nodes} 个节点，发现 {issues} 个问题，{errors} 个资源检查未完成。");
        }

        [MenuItem(MenuPath, true)]
        private static bool HasSelectedPrefab() {
            foreach (string path in SelectedAssetPaths()) {
                if (AssetDatabase.IsValidFolder(path) || IsPrefabPath(path)) return true;
            }
            return false;
        }

        private static IEnumerable<string> SelectedAssetPaths() {
            foreach (Object selected in Selection.objects) {
                if (EditorUtility.IsPersistent(selected)) yield return AssetDatabase.GetAssetPath(selected);
            }
        }

        private static bool IsPrefabPath(string path) {
            return path.EndsWith(".prefab", StringComparison.OrdinalIgnoreCase);
        }

        private static SortedSet<string> GetSelectedPrefabPaths() {
            var paths = new SortedSet<string>(StringComparer.Ordinal);
            var folders = new List<string>();
            foreach (string path in SelectedAssetPaths()) {
                if (AssetDatabase.IsValidFolder(path)) folders.Add(path);
                else if (IsPrefabPath(path)) paths.Add(path);
            }
            if (folders.Count > 0) {
                foreach (string guid in AssetDatabase.FindAssets("t:Prefab", folders.ToArray())) {
                    string path = AssetDatabase.GUIDToAssetPath(guid);
                    if (IsPrefabPath(path)) paths.Add(path);
                }
            }
            return paths;
        }

        private static List<FieldInfo> FindRequiredFields(Type componentType) {
            var fields = new List<FieldInfo>();
            const BindingFlags flags = BindingFlags.DeclaredOnly | BindingFlags.Instance |
                                       BindingFlags.Public | BindingFlags.NonPublic;
            for (var type = componentType; type != typeof(MonoBehaviour); type = type.BaseType) {
                foreach (var field in type.GetFields(flags)) {
                    if (field.IsDefined(typeof(PrefabRequiredAttribute), false)) fields.Add(field);
                }
            }
            return fields;
        }

        private static void Report(string assetPath, Transform root, Transform node, string message) {
            var segments = new Stack<string>();
            for (var current = node; current != root; current = current.parent) {
                segments.Push($"{current.name}[{current.GetSiblingIndex()}]");
            }
            segments.Push(root.name);
            Debug.LogWarning($"[Prefab Audit] {assetPath} | {string.Join("/", segments)} | {message}", node.gameObject);
        }
    }
}
