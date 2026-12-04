using System;
using System.Collections;
using UnityEngine;

namespace UnityDevelopTool.Samples.Startup {
    public enum StartupPhase { Loading, Ready, Failed, Disposed }

    public sealed class StartupDemo : MonoBehaviour {
        public StartupPhase Phase { get; private set; } = StartupPhase.Disposed;
        public string Account { get; private set; }
        public string Snapshot { get; private set; }
        public int Generation { get; private set; }
        public event Action Changed;

        private void OnEnable() {
            BeginLoad("A", 2, false);
        }

        public void BeginLoad(string account, int delayFrames, bool fail) {
            if (!isActiveAndEnabled) throw new InvalidOperationException("Enable the loader before starting.");
            if (string.IsNullOrWhiteSpace(account)) throw new ArgumentException("Select an account.", nameof(account));
            if (delayFrames < 1) throw new ArgumentOutOfRangeException(nameof(delayFrames));
            int generation = ++Generation;
            Account = account;
            Snapshot = null;
            Phase = StartupPhase.Loading;
            StartCoroutine(ReadSnapshot(account, generation, delayFrames, fail));
            Changed?.Invoke();
        }

        private IEnumerator ReadSnapshot(string account, int generation, int frames, bool fail) {
            for (int i = 0; i < frames; i++) yield return null;
            if (generation != Generation || Phase != StartupPhase.Loading) yield break;
            // Publish the whole snapshot before notifying dependent components.
            Snapshot = fail ? null : "save/" + account;
            Phase = fail ? StartupPhase.Failed : StartupPhase.Ready;
            Changed?.Invoke();
        }

        [ContextMenu("Demo/Fail current account load")]
        public void FailLoad() {
            BeginLoad(Account, 1, true);
        }

        [ContextMenu("Demo/Retry current account")]
        public void Retry() {
            BeginLoad(Account, 1, false);
        }

        [ContextMenu("Demo/Switch from slow A to B")]
        public void SwitchDuringLoad() {
            BeginLoad("A", 5, false);
            BeginLoad("B", 1, false);
        }

        private void OnDisable() {
            Generation++;
            StopAllCoroutines();
            Snapshot = null;
            Phase = StartupPhase.Disposed;
            Changed?.Invoke();
        }
    }
}
