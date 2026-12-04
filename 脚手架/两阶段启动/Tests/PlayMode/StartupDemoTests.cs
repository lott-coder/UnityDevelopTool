using System.Collections;
using System.Collections.Generic;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.TestTools;

namespace UnityDevelopTool.Samples.Startup.Tests {
    public sealed class StartupDemoTests {
        private GameObject host;
        private StartupDemo loader;
        private StartupConsumer consumer;

        [SetUp]
        public void SetUp() {
            host = new GameObject("Startup test");
            loader = host.AddComponent<StartupDemo>();
            consumer = host.AddComponent<StartupConsumer>();
        }

        [TearDown]
        public void TearDown() {
            Object.DestroyImmediate(host);
        }

        [UnityTest]
        public IEnumerator FailedLoadCanRetryAndLateConsumerReadsCurrentSnapshot() {
            loader.FailLoad();
            for (int i = 0; i < 3; i++) yield return null;
            Assert.AreEqual(StartupPhase.Failed, loader.Phase);
            Assert.IsNull(consumer.ActiveSnapshot);
            consumer.enabled = false;
            loader.Retry();
            Assert.AreEqual(StartupPhase.Loading, loader.Phase);
            for (int i = 0; i < 3; i++) yield return null;
            Assert.AreEqual(StartupPhase.Ready, loader.Phase);
            consumer.enabled = true;
            Assert.AreEqual("save/A", consumer.ActiveSnapshot);
        }

        [UnityTest]
        public IEnumerator OldCallbackCannotPublishAfterAccountSwitch() {
            var published = new List<string>();
            loader.Changed += () => {
                if (loader.Phase == StartupPhase.Ready) published.Add(loader.Snapshot);
            };
            loader.SwitchDuringLoad();
            Assert.IsNull(consumer.ActiveSnapshot);
            for (int i = 0; i < 8; i++) yield return null;
            CollectionAssert.AreEqual(new[] { "save/B" }, published);
            Assert.AreEqual("save/B", consumer.ActiveSnapshot);
        }
    }
}
