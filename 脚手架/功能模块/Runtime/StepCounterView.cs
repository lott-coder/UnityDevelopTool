using UnityEngine;
using UnityEngine.Events;

namespace UnityDevelopTool.Samples.Progress {
    [System.Serializable]
    public sealed class ProgressLabelEvent : UnityEvent<string> { }

    public sealed class StepCounterView : MonoBehaviour {
        [SerializeField] private StepCounter source;
        [SerializeField] private ProgressLabelEvent labelChanged = new ProgressLabelEvent();
        private StepProgress observed;

        private void OnEnable() {
            if (source == null) {
                Debug.LogError("Assign the StepCounter source.", this);
                return;
            }
            observed = source.Progress;
            observed.Changed += Render;
            Render();
        }

        private void OnDisable() {
            if (observed == null) return;
            observed.Changed -= Render;
            observed = null;
        }

        private void Render() {
            labelChanged.Invoke($"{observed.Current}/{observed.Target}");
        }
    }
}
