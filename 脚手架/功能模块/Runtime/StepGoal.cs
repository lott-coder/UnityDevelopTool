using UnityEngine;

namespace UnityDevelopTool.Samples.Progress {
    [CreateAssetMenu(menuName = "Unity Develop Tool/Step Goal")]
    public sealed class StepGoal : ScriptableObject {
        [SerializeField, Min(1)] private int target = 3;
        public int Target => Mathf.Max(1, target);
    }
}
