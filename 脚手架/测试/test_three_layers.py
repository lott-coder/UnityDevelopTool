import concurrent.futures
from contextlib import redirect_stderr
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


KIT = Path(__file__).resolve().parents[2]
LIB = KIT / "AI工具链/归档"
sys.path.insert(0,str(LIB))
import archive_store
from archive_markdown import DeltaError, merge_spec


def scenario(op, rid, title, result):
    return f"## {op} {rid} — {title}\n\n### 场景: 重试\n- 当 请求再次到达\n- 则 {result}\n"


class ThreeLayers(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.work = self.root/"change/shop/_tmp"

    def cli(self,*args,record=None,ok=True):
        child = subprocess.run([sys.executable,"-X","utf8","-B",str(LIB/"task.py"),*args,
                                "--project",str(self.root)], input=json.dumps(record,ensure_ascii=False),
                               capture_output=True,encoding="utf-8",timeout=20)
        self.assertEqual(child.returncode==0,ok,(child.stdout,child.stderr))
        return child.stdout.strip() if ok else child.stderr

    def archive(self, ident, ok=True, **updates):
        task={"id":ident,"module":"shop","subcategory":"claims","mode":"direct","status":"done",
              "title":"Claim","summary":"checked","verification":[{"check":"x","result":"passed","detail":"verified"}],
              "files":[],"follow_up":[]}
        return self.cli("archive","--input","-",record=dict(task,**updates),ok=ok)

    def read(self,relative):
        return (self.root/relative).read_text(encoding="utf-8")

    def test_state_rules_with_only_visual_results_get_an_advisory(self):
        for title, result, extra, expected in (
                ("重复领取", "UI 显示已领取", "", True),
                ("避免重复发放", "弹窗提示已完成", "", True),
                ("重复领取", "按钮置灰", "\n### 场景: 重开\n- 当 冷启动\n- 则 余额只增加一次", False),
                ("重复领取", "界面显示已领取，余额只增加一次", "", False),
                ("重复领取按钮文案", "按钮显示已领取", "", False),
                ("奖励面板", "UI 显示可选项", "", False)):
            with self.subTest(title=title, result=result), redirect_stderr(io.StringIO()) as messages:
                merged = merge_spec("", scenario("ADDED", "R1", title, result) + extra, "shop", "v1", "today")
                self.assertIn("## R1", merged)
                self.assertEqual("shop/R1" in messages.getvalue(), expected)

    def test_multiple_revisions_all_layers_and_stable_history(self):
        r1=scenario("ADDED","R1","领取","余额增加一次")
        r2=scenario("ADDED","R2","次数","上限为三")
        self.archive("a",behavior_changed=True,spec_delta=r1+"\n"+r2,
                     knowledge_update="## UPSERT 回放\n回放相同订单。")
        result=self.archive("b",bump="minor",spec_delta=scenario("MODIFIED","R1","领取","重启仍只增加一次")+
                            "\n## REMOVED R2\n",knowledge_update="## UPSERT 回放\n切账号后再试。\n## UPSERT 探针\n记录回调。")
        self.assertNotIn("R2",self.read("spec/shop.md"))
        self.assertIn("重启仍只增加一次",self.read("spec/shop.md"))
        self.assertIn("切账号后再试",self.read("knowledge/shop.md"))
        self.assertIn("上限为三",self.read("change/shop/claims/tasks/a/07-spec-delta.md"))
        self.assertTrue(Path(result).is_file())
        self.archive("c",knowledge_update="## REMOVED 探针")
        self.assertNotIn("探针",self.read("knowledge/shop.md"))
        self.assertEqual(json.loads(self.read("change/shop/claims/version.json"))["currentVersion"],"v0.1.1")
        self.assertIn("shop.md",self.read("knowledge/README.md"))
        self.assertIn("shop.md",self.read("spec/README.md"))

    def test_wip_gates_conflicts_and_retries(self):
        self.cli("init","--module","shop","--subcategory","claims","--id","w")
        self.cli("init","--module","shop","--subcategory","other","--id","another",ok=False)
        self.assertEqual(len(list(self.work.glob("*.md"))),6)
        delta=self.work/"07-spec-delta.md"
        delta.write_text("## MODIFIED R1 — absent\n",encoding="utf-8")
        self.cli("validate","--module","shop",ok=False)
        self.archive("w",ok=False)
        self.assertTrue(delta.exists())
        self.assertIn("归档校验失败",self.read("change/shop/_tmp/05-issues.md"))
        self.assertEqual(json.loads(self.read("change/shop/version.json"))["status"],"wip")
        self.assertFalse((self.root/"spec/shop.md").exists())
        delta.write_text(scenario("ADDED","R1","首次","成功"),encoding="utf-8")
        self.assertIn("+## R1",self.cli("spec-diff","--module","shop"))
        self.archive("w",mode="workflow",behavior_changed=True)
        self.assertEqual(list(self.work.iterdir()),[])
        self.archive("w",mode="workflow",behavior_changed=True)
        self.assertEqual(len(json.loads(self.read("change/shop/claims/version.json"))["versions"]),1)

    def test_stale_plan_and_optimistic_direct_updates(self):
        self.cli("init","--module","shop","--subcategory","claims","--id","w")
        (self.work/"07-spec-delta.md").write_text(scenario("ADDED","R1","one","first"),encoding="utf8")
        self.archive("concurrent",subcategory="other",spec_delta=scenario("ADDED","R2","two","second"))
        self.assertIn("Baseline changed",self.archive("w",ok=False))
        self.cli("rebase","--module","shop","--id","w")
        self.archive("w")
        for key in ("R1","R2"):
            self.assertIn(key,self.read("spec/shop.md"))
        self.archive("stale",spec_base=None,spec_delta="## REMOVED R2",ok=False)

    def test_unverified_and_missing_delta(self):
        self.archive("missing",behavior_changed=True,ok=False)
        self.assertFalse((self.root/"change/versions.json").exists())
        self.archive("blocked",status="blocked",behavior_changed=True,spec_delta=scenario("ADDED","R1","x","draft"),
                     knowledge_update="## UPSERT tip\nA hypothesis")
        self.assertFalse((self.root/"spec/shop.md").exists())
        self.assertFalse((self.root/"knowledge/shop.md").exists())
        self.assertIn("draft",self.read("change/shop/claims/tasks/blocked/07-spec-delta.md"))

    def test_cross_module_number_spaces_and_all_or_nothing(self):
        self.archive("start",spec_delta="## shop 模块\n"+scenario("ADDED","R1","shop","s")+
                     "\n## economy 模块\n"+scenario("ADDED","R1","coins","e"),
                     knowledge_update="## economy 模块\n## UPSERT 钱包\n余额入口。")
        self.assertIn("余额入口",self.read("knowledge/economy.md"))
        old_shop=self.read("spec/shop.md")
        proposed=scenario("MODIFIED","R1","shop","s2")+"\n## 跨模块变更（归档时同步合并 spec/economy.md）\n"
        self.archive("bad",spec_delta=proposed+scenario("MODIFIED","R9（economy）","coins","e2"),ok=False)
        self.assertEqual(self.read("spec/shop.md"),old_shop)
        self.archive("next",spec_delta=proposed+scenario("MODIFIED","R1（economy）","coins","e2"))
        self.assertIn("e2",self.read("spec/economy.md"))
        self.assertIn("s2",self.read("spec/shop.md"))

    def test_partial_commit_recovery_never_overwrites_external_edits(self):
        tx=archive_store.Transaction(self.root)
        tx.put("spec/m.md","A")
        tx.put("knowledge/m.md","B")
        original=archive_store.publish
        def fail_second(path,data):
            if path.parent.name=="knowledge":
                raise OSError("simulated power interruption")
            original(path,data)
        with patch.object(archive_store,"publish",side_effect=fail_second):
            with self.assertRaises(OSError):
                tx.commit()
        (self.root/"spec/m.md").write_text("manual",encoding="utf8")
        self.cli("recover",ok=False)
        self.assertEqual(self.read("spec/m.md"),"manual")
        (self.root/"spec/m.md").write_text("A",encoding="utf8")
        self.cli("recover")
        self.assertEqual(self.read("knowledge/m.md"),"B")
        self.assertFalse((self.root/archive_store.JOURNAL).exists())

    def test_distinct_concurrent_tasks_preserve_all_indices(self):
        with concurrent.futures.ThreadPoolExecutor(6) as pool:
            paths=list(pool.map(self.archive,["c"+str(i) for i in range(6)]))
        self.assertTrue(all(Path(p).exists() for p in paths))
        self.assertEqual(len(json.loads(self.read("change/versions.json"))["tasks"]),6)
        self.assertEqual(json.loads(self.read("change/shop/claims/version.json"))["currentVersion"],"v0.0.6")

    def test_original_format_adopt_workplan_and_passthrough_notes(self):
        self.work.mkdir(parents=True)
        (self.work/"01-requirements.md").write_text("已有需求\n",encoding="utf8")
        (self.work/"07-spec-delta.md").write_text(scenario("ADDED","R1","x","落地"),encoding="utf8")
        docs=self.root/"docs";docs.mkdir()
        plan=docs/"WorkPlan_v3.md"
        plan.write_text("进度统计 共 1 项 | ☐: 1 | ◐: 0 | ✓: 0\n| 模块 | 子类 | 状态 |\n"
                        "| \x60shop\x60 | \x60claims\x60 | ☐ 未开始 |\n",encoding="utf8")
        self.cli("init","--adopt","--module","shop","--subcategory","claims","--id","old")
        self.assertIn("◐ 进行中",plan.read_text(encoding="utf8"))
        self.archive("old")
        self.assertIn("✓ 已归档",plan.read_text(encoding="utf8"))
        self.assertIn("✓: 1",plan.read_text(encoding="utf8"))
        self.assertEqual(self.read("change/shop/claims/01-requirements.md"),"已有需求\n")

    def test_migration_copies_exact_historical_reports_and_notes(self):
        from task import render
        task={"id":"old-report","title":"before","mode":"direct","status":"done","summary":"old",
              "verification":[{"check":"x","detail":"x","result":"passed"}],"files":[],"follow_up":[]}
        source=self.root/"docs/task-archive/old-report.md";source.parent.mkdir(parents=True)
        source.write_bytes(render(task))
        work=self.root/"docs/workflow/old-report";work.mkdir(parents=True)
        (work/"plan.md").write_text("Original plan",encoding="utf8")
        note=self.root/"docs/knowledge/shop.md";note.parent.mkdir()
        note.write_text("# Shop\n\n## Entry\nExisting.\n",encoding="utf8")
        for _ in range(2):
            self.cli("migrate")
        dest=self.root/"change/legacy/imported/tasks/old-report.md"
        self.assertEqual(dest.read_bytes(),source.read_bytes())
        self.assertEqual(note.read_bytes(),(self.root/"knowledge/shop.md").read_bytes())
        self.assertEqual(json.loads(self.read("change/legacy/imported/version.json"))["currentVersion"],"v0.0.1")
        self.assertEqual(self.read("change/legacy/imported/tasks/old-report/plan.md"),"Original plan")
        self.assertFalse((self.root/"spec/legacy.md").exists())

    def test_original_nested_rule_is_unique_and_keeps_sibling_sections(self):
        current = (Path(__file__).parent/"fixtures/unlock.md").read_text(encoding="utf-8")
        def merge(source, op):
            return merge_spec(source, scenario(op, "R1", "新规则", "仅一次"), "unlock", "v1.0.1", "date")
        with self.assertRaises(DeltaError):
            merge(current, "ADDED")
        with self.assertRaises(DeltaError):
            merge(current + "\n## R1 — 重复\n", "MODIFIED")
        changed = merge(current, "MODIFIED")
        self.assertIn("### R1 — 新规则\n\n#### 场景:", changed)
        self.assertEqual(current.split("## 非目标")[1], changed.split("## 非目标")[1])
        removed = merge(changed, "REMOVED")
        self.assertNotIn("### R1", removed)
        self.assertIn("## 非目标", removed)

    def test_old_snapshot_continues_from_recorded_version(self):
        module, sub = "tool", "box-per-part-collision"
        index = self.root/"change"/module/sub/"version.json"
        metadata = self.root/"change"/module/"_tmp/.iteration.json"
        index.parent.mkdir(parents=True)
        snapshot = json.loads((Path(__file__).parent/"fixtures/box-per-part-collision-version.json").read_bytes())
        index.write_text(json.dumps(snapshot), encoding="utf8")
        self.cli("init", "--module", module, "--subcategory", sub, "--id", "legacy")
        state = json.loads(metadata.read_bytes())
        self.assertEqual(state["version"], "v0.6.1")
        state["version"] = "v0.0.1"  # Simulate a draft created before the converter was fixed.
        metadata.write_text(json.dumps(state), encoding="utf8")
        self.archive("legacy", module=module, subcategory=sub)
        self.archive("follow", module=module, subcategory=sub)
        history = json.loads(index.read_bytes())["versions"]
        self.assertEqual([entry["version"] for entry in history], ["v0.6.0", "v0.6.1", "v0.6.2"])
        self.assertEqual(history[0], snapshot)
        index.write_text('{"version":"v1.0.0","currentVersion":"v2.0.0"}', encoding="utf8")
        err = self.cli("init", "--module", module, "--subcategory", sub, "--id", "bad", ok=False)
        self.assertIn(f"change/{module}/{sub}/version.json", err)
        self.assertFalse(metadata.exists())

    def test_close_draft_preserves_design_and_frees_module(self):
        args = ("--module", "shop", "--subcategory", "claims")
        self.cli("init", *args, "--id", "draft")
        content = "# design\r\n保留".encode("utf-8")
        (self.work/"02-design.md").write_bytes(content)
        self.cli("close-draft", "--module", "shop", "--id", "other", ok=False)
        close = ("close-draft", "--module", "shop", "--id", "draft")
        saved = Path(self.cli(*close))
        self.assertEqual((saved/"02-design.md").read_bytes(), content)
        self.assertFalse((self.root/"change/shop/claims/version.json").exists())
        self.assertFalse(list(self.root.rglob("tasks/*.md")))
        self.cli("init", *args, "--id", "next")
        self.assertEqual(Path(self.cli(*close)), saved)
        self.assertEqual(json.loads((self.work/".iteration.json").read_bytes())["id"], "next")

    def test_expandable_first_entry_and_independent_layers(self):
        first = "## TOPIC 领取资格\n" + scenario("ADDED", "R1", "首次", "写入一次")
        self.archive("first", spec_delta=first, knowledge_update="## UPSERT 复测\n首次方法。")
        page = "spec/shop/领取资格.md"
        self.assertIn("## R1", self.read(page))
        self.assertIn("[领取资格](shop/领取资格.md)", self.read("spec/shop.md"))
        self.assertFalse((self.root/"knowledge/shop").exists())
        before = self.read(page)
        second = "## TOPIC 重置\n" + scenario("ADDED", "R2", "次日", "清除标记")
        self.archive("second", spec_delta=second, knowledge_update="## TOPIC 重置\n## UPSERT 跨日\n方法二。")
        self.assertEqual(self.read(page), before)
        self.assertIn("首次方法", self.read("knowledge/shop/general.md"))
        self.assertIn("方法二", self.read("knowledge/shop/重置.md"))
        self.archive("third", spec_delta=scenario("MODIFIED", "R1", "首次", "核对原路径"),
                     knowledge_update="## UPSERT 复测\n新方法。\n## REMOVED 跨日")
        self.assertIn("核对原路径", self.read(page))
        self.assertIn("新方法", self.read("knowledge/shop/general.md"))
        self.assertNotIn("## 跨日", self.read("knowledge/shop/重置.md"))
        self.archive("compat", spec_delta=scenario("ADDED", "R3", "旧调用", "按子分类保存"))
        self.assertIn("R3", self.read("spec/shop/claims.md"))
        self.cli("migrate")
        self.assertIn("shop.md", self.read("spec/README.md"))
        self.assertNotIn("领取资格.md", self.read("spec/README.md"))

    def test_first_split_can_file_an_existing_rule(self):
        self.archive("one", spec_delta=scenario("ADDED", "R1", "冷启动", "初次成功"),
                     knowledge_update="## UPSERT 测试入口\n旧方法。\n## UPSERT 复测\n旧说明。")
        self.archive("expand", spec_delta="## TOPIC 冷启动\n" + scenario("MODIFIED", "R1", "冷启动", "可重试"),
                     knowledge_update="## TOPIC 重试\n## UPSERT 复测\n新方法。")
        self.assertIn("可重试", self.read("spec/shop/冷启动.md"))
        self.assertFalse((self.root/"spec/shop/general.md").exists())
        self.assertNotIn("general.md", self.read("spec/shop.md"))
        self.assertIn("旧方法", self.read("knowledge/shop/general.md"))
        self.assertNotIn("## 复测", self.read("knowledge/shop/general.md"))
        self.assertIn("新方法", self.read("knowledge/shop/重试.md"))

    def test_first_split_preserves_relative_link_targets(self):
        body = ('[同层](other.md#setup) · [上层](../Assets/example.cs) · '
                '![图](<figures/a b.png>) · [站点](https://example.com/path) · [段落](#旧方法)\n\n'
                '[入口]: other.md "说明"\n\n`[例子](example.md)`\n\n```md\n[例子](example.md)\n```')
        self.archive("one", behavior_changed=False, knowledge_update="## UPSERT 旧方法\n" + body)
        self.archive("split", behavior_changed=False, knowledge_update="## TOPIC 重试\n## UPSERT 复测\n新方法。")
        expected = body.replace("other.md", "../other.md").replace("../Assets", "../../Assets")
        expected = expected.replace("<figures/", "<../figures/")
        self.assertIn(expected, self.read("knowledge/shop/general.md"))

    def test_split_page_conflicts_and_preview(self):
        self.archive("first", spec_delta="## TOPIC reset\n" + scenario("ADDED", "R1", "首次", "写入一次"))
        self.cli("init", "--module", "shop", "--subcategory", "claims", "--id", "w")
        base = json.loads(self.cli("status", "--module", "shop"))["spec_base"]
        draft = self.work/"07-spec-delta.md"
        draft.write_text("## TOPIC retries\n" + scenario("ADDED", "R2", "重试", "读回结果"), encoding="utf8")
        preview = self.cli("spec-diff", "--module", "shop")
        for path in ("spec/shop.md", "spec/shop/retries.md"):
            self.assertIn(path, preview)
        self.assertFalse((self.root/"spec/shop/retries.md").exists())
        page = self.root/"spec/shop/reset.md"
        page.write_text(self.read("spec/shop/reset.md") + "\n人工复核。\n", encoding="utf8")
        self.assertNotEqual(base, json.loads(self.cli("status", "--module", "shop"))["spec_base"])
        self.assertIn("Baseline changed", self.cli("validate", "--module", "shop", ok=False))
        self.cli("rebase", "--module", "shop", "--id", "w")
        self.cli("validate", "--module", "shop")
        self.archive("w", mode="workflow", behavior_changed=True)
        self.archive("w", mode="workflow", behavior_changed=True)
        self.assertIn("人工复核", self.read("spec/shop/reset.md"))
        self.assertEqual(len(json.loads(self.read("change/shop/claims/version.json"))["versions"]), 2)
        self.assertIn("Baseline changed", self.archive("stale", spec_base=base, spec_delta="## REMOVED R1", ok=False))

    def test_topic_conflicts_are_atomic_across_files_and_modules(self):
        add = scenario("ADDED", "R1", "首次", "写入一次")
        self.archive("first", spec_delta="## TOPIC first\n" + add,
                     knowledge_update="## TOPIC first\n## UPSERT 入口\n服务。")
        old = self.read("spec/shop.md")
        for delta in ("## TOPIC also\n" + add, "## TOPIC ../outside\n" + add,
                      "## TOPIC first\n## REMOVED R1\n## TOPIC second\n" + add,
                      "## TOPIC empty", "## TOPIC FIRST\n## REMOVED R1"):
            self.archive("bad", spec_delta=delta, ok=False)
        self.archive("cross", spec_delta="## economy 模块\n## TOPIC money\n" + add,
                     knowledge_update="## TOPIC second\n## UPSERT 入口\n同名。", ok=False)
        self.assertFalse((self.root/"spec/economy.md").exists())
        self.assertEqual(self.read("spec/shop.md"), old)
        self.assertFalse((self.root/"spec/shop/also.md").exists())
        self.archive("valid", spec_delta="## TOPIC second\n" + scenario("ADDED", "R2", "次日", "重置") +
                     "\n## economy 模块\n## TOPIC money\n" + add)
        self.assertIn("## R1", self.read("spec/economy/money.md"))
        page = self.root/"spec/shop/second.md"
        page.write_text(page.read_text(encoding="utf8") + "\n## R1 — conflict\n", encoding="utf8")
        self.assertIn("Duplicate R1", self.archive("corrupt", spec_delta="## REMOVED R2", ok=False))

    def test_invalid_deltas(self):
        cases=["## ADDED R0 — wrong", "## ADDED R1 — missing case",
               scenario("ADDED","R1","one","one") + scenario("ADDED","R1","again","two"),
               "## ADDED R1 — missing when\n### 场景: x\n- 当\n- 则 end",
               "## ADDED R1 — missing then\n### 场景: x\n- 当 go\n- 则  ",
               "## REMOVED R1"]
        for delta in cases:
            with self.subTest(delta=delta), self.assertRaises(DeltaError):
                merge_spec("",delta,"shop","v0.0.1","2026-12-01")
        with self.assertRaises(DeltaError):
            merge_spec("# x\n## R1 — x\n## R1 — y\n",scenario("ADDED","R2","z","ok"),"shop","v0.0.1","date")
