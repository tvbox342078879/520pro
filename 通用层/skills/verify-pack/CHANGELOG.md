## v1.0.0 — 2026-12-31
- 验包技能从 ai520 仓内 `skills/` 迁入 520pro 通用层，改为自包含：四支脚本随技能 `scripts/`（verify_pack / smoke_cover_check / change_cover_check / smoke_run）。
- 项目解耦：四支均支持 `--repo <项目根>` 或从 cwd 向上找 `verify/pack.config.json`；判据脚本仍属项目 `verify/`，换项目只准备配置与项目资产。
- 修复相对回执路径按项目根解析（smoke_run）；skill_contract 四处版本登记 v1.0.0。
