using System.Collections.Generic;
using NUnit.Framework;

namespace UnityDevelopTool.Samples.Progress.Tests {
    public sealed class StepProgressTests {
        [Test]
        public void PublishesCommittedValuesAndStopsAtTarget() {
            var progress = new StepProgress(2);
            var observed = new List<int>();
            progress.Changed += () => observed.Add(progress.Current);
            Assert.IsTrue(progress.TryAdvance());
            Assert.IsTrue(progress.TryAdvance());
            Assert.IsFalse(progress.TryAdvance());
            CollectionAssert.AreEqual(new[] { 1, 2 }, observed);
            Assert.AreEqual(2, progress.Current);
        }
    }
}
