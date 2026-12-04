using System;
using UnityEngine;

namespace UnityDevelopTool.Samples {
    public sealed class UnityPerfPanelWorkload : UnityPerfWorkload {
        [SerializeField] private GameObject panel;
        [SerializeField] private string fixtureId;
        private bool restorePanel;
        private bool initiallyActive;

        public override string WorkloadId => "ui/panel-open-close-v1";
        public override string Configuration => fixtureId;

        public override void PrepareRun() {
            if (panel == null || (panel.transform.parent != null && !panel.transform.parent.gameObject.activeInHierarchy)) {
                throw new InvalidOperationException("Assign a test panel whose parents are active.");
            }
            if (transform.IsChildOf(panel.transform) || panel.GetComponentInChildren<UnityPerfCollector>(true) != null) {
                throw new InvalidOperationException("Keep the workload and collector outside the panel being measured.");
            }
            initiallyActive = panel.activeSelf;
            restorePanel = true;
            panel.SetActive(false);
        }

        public override void ExecuteSample() {
            panel.SetActive(true);
            Canvas.ForceUpdateCanvases();
            panel.SetActive(false);
        }

        public override void FinishRun() {
            if (restorePanel && panel != null) panel.SetActive(initiallyActive);
            restorePanel = false;
        }
    }
}
