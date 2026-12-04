using System;
using System.Diagnostics;

namespace UnityDevelopTool.PrefabAudit {
    /// <summary>Marks a serialized top-level Unity object reference required on the prefab asset.</summary>
    [Conditional("UNITY_EDITOR")]
    [AttributeUsage(AttributeTargets.Field, AllowMultiple = false, Inherited = false)]
    public sealed class PrefabRequiredAttribute : Attribute { }
}
