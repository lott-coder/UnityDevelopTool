using System;
using UnityEngine;

namespace UnityDevelopTool.Samples.Progress {
    public sealed class StepProgress {
        public int Current { get; private set; }
        public int Target { get; }
        public event Action Changed;

        public StepProgress(int target) {
            if (target < 1) throw new ArgumentOutOfRangeException(nameof(target));
            Target = target;
        }

        public bool TryAdvance() {
            if (Current >= Target) return false;
            Current++;
            Changed?.Invoke();
            return true;
        }
    }

    public sealed class StepCounter : MonoBehaviour {
        [SerializeField] private StepGoal settings;
        private StepProgress progress;

        public StepProgress Progress {
            get {
                if (progress != null) return progress;
                if (settings == null) throw new InvalidOperationException("Assign the Step Goal asset to StepCounter.");
                return progress = new StepProgress(settings.Target);
            }
        }

        public void Advance() {
            Progress.TryAdvance();
        }
    }
}
