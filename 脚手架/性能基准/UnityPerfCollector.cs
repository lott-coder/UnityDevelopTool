using System;
using System.Collections;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.Text;
using UnityEngine;
using UnityEngine.SceneManagement;
using Debug = UnityEngine.Debug;

namespace UnityDevelopTool.Samples {
    public sealed class UnityPerfCollector : MonoBehaviour {
        [SerializeField] private string scenario = "fixed-loop-demo";
        [SerializeField] private UnityPerfWorkload workload = null;
        [SerializeField, Min(1)] private int demoIterations = 100000;
        [SerializeField, Min(1)] private int warmupFrames = 60;
        [SerializeField, Min(20)] private int sampleFrames = 180;
        private volatile int checksum;
        private bool running;
        private bool interrupted;
        private UnityPerfWorkload activeWorkload;

        [Serializable]
        private sealed class EnvironmentInfo {
            public string platform, device, os, gpu, graphics_api, unity, build;
            public string quality, resolution, vsync, target_fps, time_scale;
        }

        [Serializable]
        private sealed class Metric {
            public string name;
            public string unit = "ms";
            public double[] samples;
            public Metric(string name, int count) {
                this.name = name;
                samples = new double[count];
            }
        }

        [Serializable]
        private sealed class Capture {
            public int schema = 1;
            public string run_id, revision, scene, scenario, workload, workload_config;
            public EnvironmentInfo environment;
            public int warmup, sample_count;
            public Metric[] metrics;
        }

        private static EnvironmentInfo ReadEnvironment() {
            return new EnvironmentInfo {
                platform = Application.platform.ToString(),
                device = SystemInfo.deviceModel,
                os = SystemInfo.operatingSystem,
                gpu = SystemInfo.graphicsDeviceName,
                graphics_api = SystemInfo.graphicsDeviceType.ToString(),
                unity = Application.unityVersion,
                build = Application.isEditor ? "editor" : (Debug.isDebugBuild ? "development" : "release"),
                quality = QualitySettings.GetQualityLevel() + "/" + QualitySettings.names[QualitySettings.GetQualityLevel()],
                resolution = Screen.width + "x" + Screen.height,
                vsync = QualitySettings.vSyncCount.ToString(CultureInfo.InvariantCulture),
                target_fps = Application.targetFrameRate.ToString(CultureInfo.InvariantCulture),
                time_scale = Time.timeScale.ToString("R", CultureInfo.InvariantCulture)
            };
        }

        [ContextMenu("Start Performance Capture")]
        public void StartBenchmark() {
            if (!Application.isPlaying || !isActiveAndEnabled || running) {
                Debug.LogWarning("[UnityPerf] Start in Play Mode on an active collector, one run at a time.");
                return;
            }
            string scenePath = SceneManager.GetActiveScene().path;
            string id = workload == null ? "builtin/fixed-loop-v1" : workload.WorkloadId;
            string config = workload == null ? "iterations=" + demoIterations : workload.Configuration;
            if (string.IsNullOrWhiteSpace(scenePath) || string.IsNullOrWhiteSpace(scenario)
                    || string.IsNullOrWhiteSpace(id) || string.IsNullOrWhiteSpace(config)
                    || demoIterations < 1 || warmupFrames < 1 || warmupFrames > 100000
                    || sampleFrames < 20 || sampleFrames > 100000) {
                Debug.LogError("[UnityPerf] Save the scene and check the workload, scenario and frame counts.");
                return;
            }
            Capture capture = new Capture {
                run_id = Guid.NewGuid().ToString("N"), revision = Application.version,
                scene = scenePath, scenario = scenario, workload = id, workload_config = config,
                environment = ReadEnvironment(), warmup = warmupFrames, sample_count = sampleFrames,
                metrics = new[] { new Metric("work_ms", sampleFrames), new Metric("frame_ms", sampleFrames) }
            };
            interrupted = false;
            running = true;
            StartCoroutine(Collect(capture, workload, demoIterations));
        }

        private IEnumerator Collect(Capture capture, UnityPerfWorkload action, int iterations) {
            bool useCustomAction = action != null;
            activeWorkload = action;
            try {
                if (action != null) {
                    action.PrepareRun();
                }
                double tickMs = 1000.0 / Stopwatch.Frequency;
                yield return null;
                for (int frame = -capture.warmup; frame < capture.sample_count; frame++) {
                    if (interrupted || (useCustomAction && action == null)) {
                        Debug.LogWarning("[UnityPerf] Sampling interrupted; capture discarded.");
                        yield break;
                    }
                    long start = Stopwatch.GetTimestamp();
                    if (useCustomAction) {
                        action.ExecuteSample();
                    } else {
                        int value = 12345;
                        for (int i = 0; i < iterations; i++) {
                            value = unchecked(value * 1664525 + 1013904223);
                        }
                        checksum = value;
                    }
                    long finished = Stopwatch.GetTimestamp();
                    yield return null;
                    long nextFrame = Stopwatch.GetTimestamp();
                    if (frame >= 0) {
                        capture.metrics[0].samples[frame] = (finished - start) * tickMs;
                        capture.metrics[1].samples[frame] = (nextFrame - start) * tickMs;
                    }
                }
                if (interrupted || capture.scene != SceneManager.GetActiveScene().path
                        || JsonUtility.ToJson(capture.environment) != JsonUtility.ToJson(ReadEnvironment())) {
                    Debug.LogWarning("[UnityPerf] Run interrupted or environment changed; capture discarded.");
                    yield break;
                }
                WriteCapture(capture);
            } finally {
                FinishCapture();
            }
        }

        private void FinishCapture() {
            running = false;
            UnityPerfWorkload action = activeWorkload;
            activeWorkload = null;
            if (action != null) {
                action.FinishRun();
            }
        }

        private static void WriteCapture(Capture capture) {
            string directory = Path.Combine(Application.persistentDataPath, "UnityPerf");
            Directory.CreateDirectory(directory);
            string path = Path.Combine(directory, "capture-" + capture.run_id + ".json");
            string temp = path + ".tmp";
            try {
                File.WriteAllText(temp, JsonUtility.ToJson(capture, true), new UTF8Encoding(false));
                File.Move(temp, path);
            } finally {
                if (File.Exists(temp)) {
                    File.Delete(temp);
                }
            }
            Debug.Log("[UnityPerf] " + path);
        }

        private void OnApplicationPause(bool paused) {
            if (paused && running) {
                interrupted = true;
            }
        }

        private void OnDisable() {
            interrupted = true;
            StopAllCoroutines();
            FinishCapture();
        }
    }
}
