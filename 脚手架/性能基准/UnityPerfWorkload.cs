using UnityEngine;

namespace UnityDevelopTool.Samples {
    /// <summary>Optional adapter for the same repeatable action in warmup and sampling.</summary>
    public abstract class UnityPerfWorkload : MonoBehaviour {
        public abstract string WorkloadId { get; }
        public abstract string Configuration { get; }
        public virtual void PrepareRun() { }
        public abstract void ExecuteSample();
        public virtual void FinishRun() { }
    }
}
