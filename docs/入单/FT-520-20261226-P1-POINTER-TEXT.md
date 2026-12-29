---
type: FT
phase: RULE
ticket_id: FT-520-20261226-P1-POINTER-TEXT
project: hub
actor: 520
author: 520
ts: 2026-12-26T01:25+08:00
rules_version: v1.68
retro: false
forward: true
verdict: PENDING
responds_to: 用户 2026-12-26「同意」（520 上轮待办 2：P1 hub 指针页残留文案）
---

# FT-520-20261226-P1-POINTER-TEXT · 清理 hub 指针页 P8/v1.68 残留旧口径

## 0 这份票解决什么

按「规则归 520、审计侧不得自行改规则」，由 520 出修订稿、用户批准后审计侧落 hub 指针页。hub `protocol/DELIVERY-RULES.md` 第 16/17/19 行仍写私有仓正文与 keysrv 分片下发，与 `RULES.ref.json:23` note、`VERSION.json:7` note 及 v1.68 真源（520pro `protocol/DELIVERY-RULES.md`）冲突。**本票不改规则正文、不改条号、不增加/退役规则**，只把指针页的指向文案收敛到真源。

## 1 取证（落点均实测）

| 落点 | 实值 |
|---|---|
| 真源 `520pro main:protocol/DELIVERY-RULES.md` | v1.68，130601B，sha1 `a6061ec6…`，sha256 `50775f93…` |
| hub `protocol/RULES.ref.json:4-9,23-25` | `source_repo=tvbox342078879/520pro`、`source_branch=main`、`source_path=protocol/DELIVERY-RULES.md`；note 明确私有仓降历史存档、keysrv `action=rules`/`manifest` 历史只读；`pointer_sha256=eab662a9…`、`pointer_bytes=5256` |
| hub `protocol/VERSION.json:7` | `rules_blob` 自 FT-20261224-01 起指 520pro 真源全文 sha1；FT-20261224-03 起分发只走 git |
| hub `protocol/DELIVERY-RULES.md:16` | `正  文   tvbox342078879/delivery-rules-private（作者私有仓，施工方无权限）` ← 过期 |
| hub `protocol/DELIVERY-RULES.md:17` | `下  发   ?action=rules&token=<token>（按角色裁剪）` ← 过期（v1.68 降历史只读） |
| hub `protocol/DELIVERY-RULES.md:19` | `校验     片 sha256 必须等于 RULES.ref.json 里 parts[角色].sha256，不等判 STALE_RULES` ← 过期（分片口径） |
| hub `origin/main` 基线 | `4a7e8f0` |

## 2 拟改范围（仅 hub 指针页同一 commit，四条）

**改动一：第 16 行**

> 旧：`正  文   tvbox342078879/delivery-rules-private（作者私有仓，施工方无权限）`
> 新：`正  文   tvbox342078879/520pro main:protocol/DELIVERY-RULES.md（规则唯一真源；delivery-rules-private 降历史存档溯源）`

**改动二：第 17 行**

> 旧：`下  发   ?action=rules&token=<token>（按角色裁剪）`
> 新：`下  发   git 唯一分发通道（520pro main）；keysrv ?action=rules 降历史只读`

**改动三：第 18 行（加注，命令不变）**

> 旧：`拉取     bash protocol/bin/pull_rules.sh`
> 新：`拉取     bash protocol/bin/pull_rules.sh（默认走 git 真源；--legacy-cloud 仅历史兜底）`

**改动四：第 19 行**

> 旧：`校验     片 sha256 必须等于 RULES.ref.json 里 parts[角色].sha256，不等判 STALE_RULES`
> 新：`校验     全文 sha256/sha1/bytes 必须等于 RULES.ref.json 的 full_*（与 520pro 真源一致），不等判 STALE_RULES / SOURCE_DRIFT`

**同步动作**：指针页逐字节变更后，由审计侧重算并更新 `protocol/RULES.ref.json` 的 `pointer_sha256` / `pointer_bytes`；`full_*` 与 `semver=v1.68` **不动**。

## 3 明确不做（划界）

| 不做 | 理由 |
|---|---|
| 改 520pro 真源正文 | 真源第 16 行无旧口径，无需改；本票属 hub 指针页残留清理 |
| 改/退役规则条号 | 不新增、不退役；与 C1 迁移（39 在效 / BROKEN 0）互不重叠 |
| 私有仓归档或删除 | 不可逆动作（B-21③），且 `parts.author.sha256` 仍需历史溯源 |
| 动 `VERSION.json` / `RULES.ref.json` 的 `full_*` | 已正确指向 520pro v1.68，无需改 |

## 4 判据（审计侧落笔后实跑）

| 判据 | 期望 |
|---|---|
| C1 指针页口径 | 第 16/17/19 行不再出现「正文在私有仓」「施工方无权限」「按角色裁剪」「片 sha256」字样，且含 `520pro` 真源路径 |
| C2 指针指纹自洽 | `RULES.ref.json.pointer_sha256` / `pointer_bytes` 与落笔后指针页逐字节一致 |
| C3 真源指纹不变 | `full_sha256=50775f93…`、`full_sha1=a6061ec6…`、`full_bytes=130601`、`semver=v1.68` 四项不变 |
| C4 规则闸 | `rules_gate.sh --check` PASS `mode=full`，四处一致（与 520pro 真源 blob 相等） |
| C5 无正文漂移 | 520pro `protocol/DELIVERY-RULES.md` sha256 落笔前后同为 `50775f93…` |

## 5 审批与落笔顺序

- `verdict: PENDING`，**未经用户批准不落笔**。
- 审计侧落笔前打回滚 tag `rollback/pre-p1-pointer-text-<hub HEAD>`，记录指纹与恢复命令（B-21）。
- 落笔后跑 C1~C5，把结果回 `outbox/520` 供 520 独立复判。
