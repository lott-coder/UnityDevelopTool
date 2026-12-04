using UnityEngine;

namespace UnityDevelopTool.Samples.Startup {
    [RequireComponent(typeof(StartupDemo))]
    public sealed class StartupConsumer : MonoBehaviour {
        private StartupDemo source;
        public string ActiveSnapshot { get; private set; }

        private void OnEnable() {
            source = GetComponent<StartupDemo>();
            source.Changed += ReadCurrentState;
            ReadCurrentState();
        }

        private void ReadCurrentState() {
            ActiveSnapshot = source.Phase == StartupPhase.Ready ? source.Snapshot : null;
            Debug.Log($"[Startup] {source.Generation} {source.Account} {source.Phase} {ActiveSnapshot}", this);
        }

        private void OnDisable() {
            source.Changed -= ReadCurrentState;
            ActiveSnapshot = null;
        }
    }
}
