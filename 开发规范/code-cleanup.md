# 重命名与批量清理

先列出受影响的类、GUID、Resources/Addressables 字符串键、反射入口、持久字段和表 ID。普通 C# 引用查询不能覆盖 Inspector、AnimationEvent 或远端配置引用。通过 Editor 移动资产并保留 .meta；序列化字段改名需要旧资产迁移策略，现有存档键另做兼容。

## 工程检查

先选一组代表资产，重新导入并在正常入口使用，再继续下一组。用 SVN/Git 差异确认清单边界；原有未提交改动独立核对。
