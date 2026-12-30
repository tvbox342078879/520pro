#!/usr/bin/env bash
# ============================================================
#  520pro · 融合部署
#  ------------------------------------------------------------
#  【融合思路】把我的"平台硬机制"接到你的"可移植业务"上：
#    · 通用层 → 用户级 ~/.codebuddy/（规则跨项目、技能被平台注册可路由）
#    · 能力层 → 两种模式二选一：
#        --user-skill      ：TVBox 装到用户级 ~/.codebuddy/（★推荐：路由可靠、跨项目、云端沙箱执行、手机可触发）
#        --capability-only ：TVBox 装到指定项目 .codebuddy/（隔离，仅本项目）
#    · 默认 user-skill = 全部装用户级（★推荐：跨项目/跨设备；2026-11-21 订正——项目级放对平台根 /workspace 也路由，旧"项目级不路由"是把技能放子目录的误判）
#    · all = 通用层→用户级 + 能力层→项目级（项目隔离版，需显式指定）
# ============================================================
set -euo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"
TARGET="$(pwd)"
SCOPE="all"          # all(默认)：通用层→用户级 + 能力层→项目级 | user-skill(旧) | generic | capability
DRY=0
TS="$(date +%Y%m%d%H%M%S)"

usage() {
  cat <<'EOF'
用法:
  bash install.sh [选项]

模式（四选一，默认 user-skill）:
  --all               ★默认/推荐：通用层→用户级 ~/.codebuddy/；能力层 tvbox→项目级 <目标>/.codebuddy/
                      （分层硬口径：通用=用户级、专用=项目级；项目根须为平台工作目录或 --target）
  --user-skill        旧模式：通用层 + TVBox 全装【用户级】（跨项目/手机可触发，保留兼容）
  --capability-only   只装能力层 TVBox 到【项目级】<目标>/.codebuddy/
  --generic-only      只装通用层到 ~/.codebuddy/（不碰 TVBox）
  --all               同默认：通用层→用户级 + 能力层→项目级（项目级须放平台根 /workspace 才路由）

其它:
  --target <目录>     能力层/项目级部署到该目录（默认当前目录）
  --dry-run           只打印将做什么，不实际写入
  -h, --help          显示帮助

部署后:
  1) 开【新会话】（规则/技能只在会话启动时加载）
  2) 手机端另按 手机指令.md 手动粘贴（规则文本无法自动同步）
  3) 回滚：安装前的整目录快照在 ~/.codebuddy/.520_state/deploy_snapshot.tar.gz（只留最近一份）
EOF
}

while [ $# -gt 0 ]; do
  case "$1" in
    --target)          TARGET="$2"; shift 2 ;;
    --target=*)        TARGET="${1#*=}"; shift ;;
    --user-skill)      SCOPE="user-skill"; shift ;;
    --capability-only) SCOPE="capability"; shift ;;
    --all)             SCOPE="all"; shift ;;
    --generic-only)    SCOPE="generic"; shift ;;
    --dry-run)         DRY=1; shift ;;
    --sync-push)       # DLVANCHOR E 组：只同步推闸正本，不重装其它；旧版 HOME 执行后 F1 转绿
      _root="$(cd "$(dirname "$0")" && pwd)"
      mkdir -p "$HOME/.codebuddy" \
        && cp "$_root/protocol/bin/push.sh" "$HOME/.codebuddy/push.sh" \
        && chmod +x "$HOME/.codebuddy/push.sh" \
        && _s="$(sha256sum "$_root/protocol/bin/push.sh" | cut -d' ' -f1)" \
        && _d="$(sha256sum "$HOME/.codebuddy/push.sh" | cut -d' ' -f1)" \
        && [ "$_s" = "$_d" ] \
        && echo " · 推闸分发：protocol/bin/push.sh → ~/.codebuddy/push.sh（sha256=${_s}，两侧一致）" \
        || { echo " ⚠ 推闸分发失败，对齐命令：bash $_root/install.sh --sync-push" >&2; exit 1; }
      exit 0 ;;
    -h|--help)         usage; exit 0 ;;
    *) echo "未知参数: $1"; echo; usage; exit 1 ;;
  esac
done

USER_DIR="$HOME/.codebuddy"
PROJ_DIR="$TARGET/.codebuddy"

# 运行时数据：装在技能 scripts/ 下、随使用增长。有的不在 git（巡检历史/库务司状态），
# 有的是「入库的种子 + 现场会增长」（探源司监测台 monitor_*.json、壳源候选 shellcrack_cands.json）。
# 覆盖安装会先删目标，这几个必须先搬走再回填，否则每装一次丢一次巡检历史/监测目标/候选。
RUNTIME_FILES="findings_history.json monitors.json space_hub_state.json monitor_targets.json monitor_domains.json monitor_pubsources.json dead_repos.json shellcrack_cands.json activity_log.json search_results.json pan_monitor_targets.json pan_monitor_queue.json"

# 运行时**目录**：整目录随使用增长，同样属本机私产，不随分发包走。
# space-hub 的 scripts/snapshots/ 是 state 写前快照（工程A 的"改坏了能回滚"保证），
# 只保文件不保目录 → 安装时整目录被 cp 进去（2026-11-12 实测 C5 镜像闸报"装副本多余"抓出）。
RUNTIME_DIRS="snapshots harvest_candidates"   # harvest_candidates：采集/解析候选暂存（v0.8.53）
#   2026-11-14 实测：该目录空目录不进 git、安装副本里没有 → harvest scan 首次必崩
#   FileNotFoundError。代码侧已补 makedirs（幂等），这里保证重装时本机采集产出被保留而不是删掉。

# 回滚快照：安装前整目录压一次，只留最近一份（v0.8.6）。
# 替代此前每个目标各留一份 .bak.<TS> —— 2026-11-12 实测 10 份目录合计 13MB，
# 其中重复内容占大半；整目录压缩后 3.2MB，且回滚点唯一、不会越装越多。
SNAP_FILE="$HOME/.codebuddy/.520_state/deploy_snapshot.tar.gz"
SNAP_OLD="$HOME/.codebuddy/.520_state/skills_snapshot.tar.gz"  # v0.8.6 及更早的旧名，升级时自动迁移

deploy_snapshot() {
  if [ "$DRY" = 1 ]; then
    echo "  [dry-run] 快照 -> $SNAP_FILE（仅一份，覆盖旧快照）"
    return 0
  fi
  local items=() p
  # 旧名迁移（v0.8.7）：skills_snapshot → deploy_snapshot，与 `tvbox snapshot`（数据快照）区分开。
  # 新旧同时存在时只留新的，避免又出现"两个版本"。
  if [ -f "$SNAP_OLD" ]; then
    if [ ! -f "$SNAP_FILE" ]; then
      mv "$SNAP_OLD" "$SNAP_FILE"
      echo "  · 旧快照改名: skills_snapshot.tar.gz → deploy_snapshot.tar.gz"
    else
      rm -f "$SNAP_OLD"
      echo "  · 已清旧名快照（新名已存在）"
    fi
  fi
  for p in skills rules agents commands scripts tvbox; do
    if [ -e "$HOME/.codebuddy/$p" ]; then items+=("$p"); fi
  done
  if [ ${#items[@]} -eq 0 ]; then return 0; fi
  mkdir -p "$(dirname "$SNAP_FILE")"
  if tar -czf "$SNAP_FILE.tmp" -C "$HOME/.codebuddy" \
       --exclude='*.bak.*' --exclude='__pycache__' "${items[@]}" 2>/dev/null; then
    mv "$SNAP_FILE.tmp" "$SNAP_FILE"
    # 清历史逐目标 .bak.<TS>（v0.8.5 及更早产物），已被整目录快照取代
    find "$HOME/.codebuddy/skills" -maxdepth 1 -type d -name '*.bak.*' -exec rm -rf {} + 2>/dev/null || true
    echo "  (安装前快照: $SNAP_FILE  $(du -h "$SNAP_FILE" | cut -f1)，只留这一份)"
  else
    rm -f "$SNAP_FILE.tmp"
    echo "  ⚠ 快照失败（不阻断安装；回滚真源在仓库 git）"
  fi
}

cp_bak() {  # cp_bak <src> <dst>
  local src="$1" dst="$2"
  if [ "$DRY" = 1 ]; then
    echo "  [dry-run] $src  ->  $dst"
    return 0
  fi
  case "$dst" in
    ""|"/"|"$HOME") echo "  ✗ 拒绝操作危险路径: '$dst'"; return 1 ;;
  esac
  mkdir -p "$(dirname "$dst")"
  # 逐目标 .bak 已废弃（v0.8.6）：备份统一由 deploy_snapshot 在安装前做一份整目录快照（与 tvbox snapshot 数据快照无关）
  # 覆盖安装：先删目标再拷。此前直接 `cp -r src dst` 且 dst 已存在时，
  # cp 会把源拷成 dst/basename —— 2026-11-12 实测生成
  # ~/.codebuddy/skills/tvbox-core/tvbox-core 全量副本（1.1M），
  # 技能目录里出现"第二份实现"，改哪份生效都说不清。
  local tmpdir="" f d
  if [ -d "$dst/scripts" ]; then
    for f in $RUNTIME_FILES; do
      [ -e "$dst/scripts/$f" ] || continue
      [ -n "$tmpdir" ] || tmpdir="$(mktemp -d)"
      cp -a "$dst/scripts/$f" "$tmpdir/$f"
    done
    # ★ v0.8.16（工程D 修）：运行时**目录**同样要保现场（快照目录有几十份历史态，
    #   丢了就失去"改坏了能回滚"的保证）。只保文件不保目录，是工程A 的遗漏。
    for d in $RUNTIME_DIRS; do
      [ -d "$dst/scripts/$d" ] || continue
      [ -n "$tmpdir" ] || tmpdir="$(mktemp -d)"
      cp -a "$dst/scripts/$d" "$tmpdir/$d"
    done
  fi
  if [ -e "$dst" ]; then rm -rf "$dst"; fi
  cp -r "$src" "$dst"
  # ★ 源目录里的运行时文件是**本机私产**（186 条监测目标 / 死册 / 候选册 / state），
  #   绝不能随安装漏到目标机：gitignore 只挡 git clone，挡不住"从仓库目录 cp 过去"。
  #   2026-11-12 实测：HOME=/tmp/blank 空机安装后探源司里出现 185 个目标——就是这一步漏的。
  #   所以 cp 完先删源带来的那份，再回填现场那份（若有）。
  if [ -d "$dst/scripts" ]; then
    for f in $RUNTIME_FILES; do
      [ -e "$dst/scripts/$f" ] && rm -f "$dst/scripts/$f"
    done
    # 运行时目录同理：本机快照不许随分发包走（2026-11-12 实测：space-hub 的 snapshots/
    # 被整目录拷进安装副本，C5 镜像闸报"装副本多余"抓出——分发包里带着别人的历史状态）
    for d in $RUNTIME_DIRS; do
      [ -d "$dst/scripts/$d" ] && rm -rf "$dst/scripts/$d"
    done
  fi
  if [ -n "$tmpdir" ]; then
    mkdir -p "$dst/scripts"
    local kept=""
    for f in $RUNTIME_FILES; do
      [ -e "$tmpdir/$f" ] || continue
      # 现场优先：仓库工作区里可能残留一份过期的运行时文件，装完不能反把现场盖掉
      cp -a "$tmpdir/$f" "$dst/scripts/$f"
      kept="$kept $f"
    done
    for d in $RUNTIME_DIRS; do
      [ -d "$tmpdir/$d" ] || continue
      cp -a "$tmpdir/$d" "$dst/scripts/$d"
      kept="$kept $d/"
    done
    rm -rf "$tmpdir"
    echo "  · 已保留运行时数据（${kept:-无}）"
  fi
  echo "  ✓ $dst"
}

check_no_nested() {  # 防 cp 语义回归：技能目录里不允许再出现同名子目录
  local base="$1" name
  [ -d "$base" ] || return 0
  name="$(basename "$base")"
  if [ -d "$base/$name" ]; then
    echo "  ✗ 嵌套副本：$base/$name"
    return 1
  fi
  return 0
}

# ★ v0.8.15（工程C）：技能契约校验（结构/头部/描述五组/版本三处/镜像 sha）。
# 为什么必须在安装器里跑：镜像闸只比「源 ↔ 装副本」，装完不校验就等于把
# "装漏一个文件 / 装成旧版"留给下次巡检才发现（2026-11-12 实际发生过）。
# 只读、只告警不中断：契约失败说明分发件有问题，但不该让用户装到一半卡住。
check_contract() {
  [ -f "$ROOT/verify/skill_contract_check.py" ] || { echo " · 无 verify/skill_contract_check.py（lite 形状），跳过契约自检"; return 0; }
  local roots=() spec idir layer coco nok extra
  case "$SCOPE" in
    capability) roots=("$PROJ_DIR/skills|能力层") ;;
    all)        roots=("$USER_DIR/skills|通用层" "$PROJ_DIR/skills|能力层") ;;
    *)          roots=("$USER_DIR/skills|通用层") ;;
  esac
  for spec in "${roots[@]}"; do
    idir="${spec%%|*}"; layer="${spec##*|}"
    extra=""
    [ -d "$idir" ] && extra="--require-mirror"
    if coco="$(python3 "$ROOT/verify/skill_contract_check.py" --repo "$ROOT" --install "$idir" --layer "$layer" $extra 2>&1)"; then
      nok="$(printf '%s\n' "$coco" | grep -c '  ✓ \[' || true)"
      echo " · 自检[$idir·$layer]：技能契约通过（$nok 项，$([ -n "$extra" ] && echo '镜像 sha 一致' || echo '未装跳过')）"
    else
      echo " ⚠ 自检[$idir]：技能契约有失败项（分发件可能缺件/旧版）——详情："
      printf '%s\n' "$coco" | grep '  ✗ \[' | head -8 | sed 's/^/     /'
      echo "    修完重跑：python3 $ROOT/verify/skill_contract_check.py"
    fi
  done
}

deploy_generic_user() {
  echo
  echo "【通用层 → $USER_DIR】（跨项目，平台注册可路由）"
  cp_bak "$ROOT/通用层/rules/core-8.md" "$USER_DIR/rules/core-8.md"
  cp_bak "$ROOT/通用层/rules/施工纪律.md" "$USER_DIR/rules/施工纪律.md"
  cp_bak "$ROOT/通用层/rules/判定真源.md" "$USER_DIR/rules/判定真源.md"
  # 装机后校验（v1.71 · 挂 D-26 附八）：三件规则装完必须与真源逐字一致。
  # 码位分工（D-26 附八①）：6 = BOOT_STALE（装了但内容不对）→ 处置是重装；
  # 7 = 规则落后该拉新（由 rules_fresh.sh 与 next_anchor 硬态给出）→ 处置是拉新。
  # 两者处置不同，不得混用，故占用两个码位。
  if [ "$DRY" = 0 ]; then
    local _bc_bad=0 _bc_f _bc_src _bc_dst
    for _bc_f in core-8.md 施工纪律.md 判定真源.md; do
      if [ ! -f "$ROOT/通用层/rules/$_bc_f" ]; then
        echo "  ✗ BOOT_CHECK 真源缺件：通用层/rules/$_bc_f" >&2
        _bc_bad=1; continue
      fi
      if [ ! -f "$USER_DIR/rules/$_bc_f" ]; then
        echo "  ✗ BOOT_CHECK 装机缺件：$USER_DIR/rules/$_bc_f" >&2
        _bc_bad=1; continue
      fi
      _bc_src="$(sha256sum "$ROOT/通用层/rules/$_bc_f" 2>/dev/null | cut -d' ' -f1 || true)"
      _bc_dst="$(sha256sum "$USER_DIR/rules/$_bc_f" 2>/dev/null | cut -d' ' -f1 || true)"
      if [ "$_bc_src" != "$_bc_dst" ]; then
        echo "  ✗ BOOT_CHECK 内容不符：$_bc_f 真源=${_bc_src:0:12} 装机=${_bc_dst:0:12}" >&2
        _bc_bad=1
      fi
    done
    if [ "$_bc_bad" != 0 ]; then
      echo "  ✗ BOOT_STALE（rc=6）：三件规则装机与真源不一致。处置：bash $ROOT/bootstrap.sh <repo> --install" >&2
      exit 6
    fi
    echo "  ✅ BOOT_CHECK 三件规则装机一致（core-8 / 施工纪律 / 判定真源）"
  fi
  # 规则新鲜度（v1.71 · T1-0 挂点②）：装机后必须确认本仓正文与 git 真源同版。
  # 码位分工（D-26 附八①）：6 = BOOT_STALE（装了但内容不对，处置=重装）
  #                          7 = 规则落后该拉新（处置=git pull 取新正文）
  # 两者处置不同，不得混用，故各占一个码位。
  if [ "$DRY" = 0 ] && [ -f "$ROOT/protocol/bin/pull_rules.sh" ]; then
    if _pr_out="$(bash "$ROOT/protocol/bin/pull_rules.sh" --quiet 2>&1)"; then
      echo "  · 规则新鲜度：$_pr_out"
    else
      _pr_rc=$?
      echo "  ✗ RULES_STALE（rc=7）：本仓规则与真源不同版（pull_rules rc=$_pr_rc）" >&2
      printf '%s\n' "$_pr_out" | sed 's/^/     /' >&2
      echo "  ✗ 处置：git pull 取回最新正文与 RULES.ref.json 后重跑装机；不要手改 full_*，不要跑 --write 把本地正文盖章成新版" >&2
      exit 7
    fi
  fi
  # 身份认领表分发（INSTR-520-20261217-111 C2）：真源唯一在 protocol/bin/actor_map.json，
  # 安装副本由本行产生；防历史手工散落副本漂移（真源改了副本没跟，回传口配错没人看见）。
  cp_bak "$ROOT/protocol/bin/actor_map.json" "$USER_DIR/protocol/bin/actor_map.json"
  # T1-0：pull_rules 随装机下发（下的是脚本，不下全文；与 actor_map.json 同目录，不另建目录）
  if [ -f "$ROOT/protocol/bin/pull_rules.sh" ]; then
    cp_bak "$ROOT/protocol/bin/pull_rules.sh" "$USER_DIR/protocol/bin/pull_rules.sh"
    chmod +x "$USER_DIR/protocol/bin/pull_rules.sh" 2>/dev/null || true
    echo "  · 规则验真器已装：$USER_DIR/protocol/bin/pull_rules.sh"
  fi
  for d in "$ROOT"/通用层/skills/*/; do
    [ -d "$d" ] || continue
    cp_bak "$d" "$USER_DIR/skills/$(basename "$d")"
  done
  # 经验闭环 v3 步骤3：经验数据真源装到用户级，跨项目/跨会话共享。
  # 首次复制种子（仓内 git 版本化，随 push/pull 跨设备）；已存在则跳过——
  # 用户级是运行时真源（reuse_count/retired 会累积写回），覆盖=洗掉实战命中（假账）。
  # 路径解析已去 root/last_repo 依赖，换仓不静默空转。
  local expdir="$HOME/.codebuddy/experience"
  if [ "$DRY" = 0 ]; then mkdir -p "$expdir"; fi
  for f in experience_recurrence.json 病号映射表.json; do
    local src
    if [ "$f" = "experience_recurrence.json" ]; then src="$ROOT/$f"; else src="$ROOT/verify/$f"; fi
    if [ -f "$src" ] && [ ! -f "$expdir/$f" ]; then
      cp_bak "$src" "$expdir/$f"
      echo "  · 经验数据种子已装：$f（用户级副本，已存在则不覆盖）"
    elif [ -f "$expdir/$f" ]; then
      echo "  · 经验数据已存在，跳过（保护运行时数据）：$f"
    fi
  done
}

adapt_paths() {  # 把技能里硬编码的 /root/.codebuddy 改成当前 HOME 可解析
  local dir="$1"
  [ "$DRY" = 1 ] && return 0
  [ -d "$dir" ] || return 0
  command -v python3 >/dev/null 2>&1 || { echo "  · 无 python3，跳过路径适配"; return 0; }
  [ -f "$ROOT/能力层/tvbox/fix_paths.py" ] || return 0
  local out
  out="$(python3 "$ROOT/能力层/tvbox/fix_paths.py" "$dir" 2>/dev/null | tail -1)"
  [ -n "$out" ] && echo "  · 路径适配：$out"
}

deploy_tvbox_user() {
  echo
  echo "【TVBox 能力 → $USER_DIR】（★用户级：路由可靠、云端可执行）"
  for d in "$ROOT"/能力层/tvbox/skills/*/; do
    [ -d "$d" ] || continue
    cp_bak "$d" "$USER_DIR/skills/$(basename "$d")"
  done
  adapt_paths "$USER_DIR/skills"
  for f in "$ROOT"/能力层/tvbox/agents/*.md; do
    [ -e "$f" ] || continue
    cp_bak "$f" "$USER_DIR/agents/$(basename "$f")"
  done
  for f in "$ROOT"/能力层/tvbox/commands/*.md; do
    [ -e "$f" ] || continue
    cp_bak "$f" "$USER_DIR/commands/$(basename "$f")"
  done
  for f in "$ROOT"/能力层/tvbox/scripts/*.py; do
    [ -e "$f" ] || continue
    cp_bak "$f" "$USER_DIR/scripts/$(basename "$f")"
  done
  # lite 形状不含配置模板，缺失时跳过（不阻断安装）
  if [ -e "$ROOT/能力层/tvbox/master_config.example.json" ]; then
    cp_bak "$ROOT/能力层/tvbox/master_config.example.json" "$USER_DIR/tvbox/master_config.example.json"
  else
    echo "  · 无 master_config.example.json（lite 形状正常，跳过）"
  fi
}

deploy_capability_project() {
  echo
  echo "【能力层 → $PROJ_DIR】（项目隔离）"
  cp_bak "$ROOT/通用层/rules/zh-style.md" "$PROJ_DIR/rules/zh-style.md"
  cp_bak "$ROOT/能力层/tvbox/CODEBUDDY.md" "$PROJ_DIR/CODEBUDDY.md"
  for f in "$ROOT"/能力层/tvbox/rules/*.md; do
    [ -e "$f" ] || continue
    cp_bak "$f" "$PROJ_DIR/rules/$(basename "$f")"
  done
  for d in "$ROOT"/能力层/tvbox/skills/*/; do
    [ -d "$d" ] || continue
    cp_bak "$d" "$PROJ_DIR/skills/$(basename "$d")"
  done
  adapt_paths "$PROJ_DIR/skills"
  for f in "$ROOT"/能力层/tvbox/agents/*.md; do
    [ -e "$f" ] || continue
    cp_bak "$f" "$PROJ_DIR/agents/$(basename "$f")"
  done
  for f in "$ROOT"/能力层/tvbox/commands/*.md; do
    [ -e "$f" ] || continue
    cp_bak "$f" "$PROJ_DIR/commands/$(basename "$f")"
  done
  for f in "$ROOT"/能力层/tvbox/scripts/*.py; do
    [ -e "$f" ] || continue
    cp_bak "$f" "$PROJ_DIR/scripts/$(basename "$f")"
  done
  if [ ! -e "$TARGET/master_config.json" ] && [ "$DRY" = 0 ]; then
    cp "$ROOT/能力层/tvbox/master_config.example.json" "$TARGET/master_config.json"
    echo "  ✓ $TARGET/master_config.json （示例模板，请填入你的源）"
  elif [ "$DRY" = 1 ]; then
    echo "  [dry-run] 若不存在则复制 master_config.example.json -> $TARGET/master_config.json"
  else
    echo "  · 已存在 $TARGET/master_config.json，跳过（不覆盖真配置）"
  fi
}

echo "════════════════════════════════════════════════════"
echo " 520pro 部署   mode=$SCOPE   target=$TARGET   dry=$DRY"
echo " 源: $ROOT"
echo "════════════════════════════════════════════════════"
echo
echo "【清单完整性】（093 D3：缺件在写盘前就 FAIL，不装到一半才炸）"
if [ -f "$ROOT/verify/manifest_complete.py" ] && [ -d "$ROOT/.git" ]; then
  if python3 "$ROOT/verify/manifest_complete.py" --repo "$ROOT" --rev HEAD --shape both; then
    :
  else
    _mrc=$?
    if [ "$_mrc" = 2 ]; then
      echo "错误：MANIFEST.sync_shape 有缺件（上方列名），拒绝安装。先补仓再装。" >&2
      exit 2
    fi
    echo " ⚠ 清单完整性无法判定（rc=$_mrc），继续安装但记 UNKNOWN（不冒充通过）" >&2
  fi
else
  echo " · 无 .git 或判据缺失：清单完整性记为无法判定（分发副本场景）"
fi
echo
echo "【安装前快照】（回滚点唯一，覆盖旧快照）"
deploy_snapshot

case "$SCOPE" in
  generic)
    deploy_generic_user ;;
  user-skill)
    deploy_generic_user
    deploy_tvbox_user ;;
  capability)
    deploy_capability_project ;;
  all)
    deploy_generic_user
    deploy_capability_project ;;
esac

# 自检①：技能契约（只读；dry-run 也跑——接线本身要能被验证）
check_contract

# 安装后自检：技能目录里不许出现嵌套同名副本（cp -r 语义回归的硬信号）
if [ "$DRY" = 0 ]; then
  bad=0
  for base in "$USER_DIR"/skills/*/ "$PROJ_DIR"/skills/*/; do
    [ -d "$base" ] || continue
    check_no_nested "${base%/}" || bad=1
  done
  if [ "$bad" = 1 ]; then
    echo
    echo " ✗ 自检失败：存在嵌套副本（install.sh 的 cp_bak 已修复，出现即说明有历史残留），"
    echo "   删掉上面列出的目录后重装。"
    exit 1
  fi
  echo " · 自检：技能目录无嵌套副本"
  # 记录部署版本：bootstrap 迁移器与巡检对账都读这里；不写会让下次 bootstrap 重放迁移
  if [ -f "$ROOT/VERSION" ]; then
    mkdir -p "$HOME/.codebuddy/.520_state"
    cp "$ROOT/VERSION" "$HOME/.codebuddy/.520_state/version"
    echo " · 部署版本: $(cat "$HOME/.codebuddy/.520_state/version")"
  fi
  # 账号接管 + 演化记账（v0.8.12）
  # ① adopt：新账号（云端全空）→ 按蓝图建齐；老账号（有历史）→ 认领已有 + 登记存量（不搬不删）；
  #    别人的空间 → 拒绝并在终端说明。这样"装完就有库"和"老账号接得住以前的东西"是同一入口。
  # ② evolve-log：把这一版装了什么写进「🧬 生态演化」台账，可逐版追溯。
  # 两步都失败只告警，不中断安装——没网/没授权/没空间都不该让装到一半失败。
  if [ -f "$USER_DIR/skills/space-hub/scripts/space_hub.py" ]; then
    python3 "$USER_DIR/skills/space-hub/scripts/space_hub.py" adopt 2>&1 | sed 's/^/   /' || true
    python3 "$USER_DIR/skills/space-hub/scripts/space_hub.py" evolve-log \
      --version "$(cat "$ROOT/VERSION" 2>/dev/null)" \
      --manifest "$ROOT/MANIFEST.json" 2>&1 | sed 's/^/   /' || true
  fi
fi

# ★ D5（INSTR-093）：钩子单模型——只用 core.hooksPath 一种，不再往 .git/hooks 复制。
#   历史两套并存（install.sh 复制到 .git/hooks + install_hooks.py 设 core.hooksPath）
#   会让"哪套在跑"说不清；093 要求只留一种，且 .git/hooks 残留（非 .sample）由安装器清理。
if [ "$DRY" = 0 ] && git -C "$ROOT" rev-parse --git-dir >/dev/null 2>&1; then
  git -C "$ROOT" config core.hooksPath hooks
  echo " · 钩子目录：core.hooksPath=hooks（单一模型；源钩在 $ROOT/hooks，不再复制）"
  if [ -d "$ROOT/.git/hooks" ]; then
    _leftover="$(find "$ROOT/.git/hooks" -maxdepth 1 -type f ! -name '*.sample' 2>/dev/null || true)"
    if [ -n "$_leftover" ]; then
      printf '%s\n' "$_leftover" | while IFS= read -r _f; do
        rm -f "$_f" && echo " · 已清历史残留钩子：${_f#$ROOT/}"
      done
    fi
  fi
  _hp="$(git -C "$ROOT" config --get core.hooksPath 2>/dev/null || true)"
  if [ "$_hp" = "hooks" ]; then
    echo " · 自证：core.hooksPath=$_hp，实际钩子目录 $(cd "$ROOT/hooks" && pwd)（含 $(ls "$ROOT/hooks" | grep -v '\.sample$' | tr '\n' ' ')）"
  else
    echo " ⚠ 自证失败：core.hooksPath=$_hp（期望 hooks）" >&2
  fi
  # CI-003 装器自证（判据已改为读 core.hooksPath，不再是 .git/hooks）
  if [ -f "$ROOT/protocol/bin/install_prepush.sh" ]; then
    bash "$ROOT/protocol/bin/install_prepush.sh" --check \
      && echo " · CI-003 pre-push 装器自证：OK（接线在位 + 安装态一致）" \
      || echo " ⚠ CI-003 pre-push 装器自证：FAIL（重跑 bash protocol/bin/install_prepush.sh）"
  fi
fi

# ★ 090-T2（INSTR-090 T2）：推闸真身分发。仓是源、家目录是分发副本（不是反过来）。
#   本仓正本 protocol/bin/push.sh → ~/.codebuddy/push.sh；hooks/git_push_safe.sh 优先用仓内正本。
if [ -f "$ROOT/protocol/bin/push.sh" ]; then
  mkdir -p "$HOME/.codebuddy" 2>/dev/null \
    && cp "$ROOT/protocol/bin/push.sh" "$HOME/.codebuddy/push.sh" \
    && chmod +x "$HOME/.codebuddy/push.sh" \
    && _push_src_sha="$(sha256sum "$ROOT/protocol/bin/push.sh" | cut -d' ' -f1)" \
    && _push_dst_sha="$(sha256sum "$HOME/.codebuddy/push.sh" | cut -d' ' -f1)" \
    && [ "$_push_src_sha" = "$_push_dst_sha" ] \
    && echo " · 推闸分发：protocol/bin/push.sh → ~/.codebuddy/push.sh（sha ${_push_src_sha:0:12}，两侧一致）" \
    || echo " ⚠ 推闸分发失败或两侧 sha 不一致；对齐命令：bash $ROOT/install.sh --sync-push（hooks/git_push_safe.sh 仍优先用仓内正本）"
fi

# ★ v0.8.39：锚点钩子装到用户级（PreToolUse·Bash 提示 + UserPromptSubmit 注入）。
#   为什么在用户级：钩子按宿主配置生效，只有 ~/.codebuddy/hooks + settings.json 这条链
#   能跨项目工作；仓库内 hooks/next_anchor.py 只是真源，换机靠这一步重建。
#   两条通道（v0.8.44 实测后分开，别合并）：
#     UserPromptSubmit.additionalContext → 进模型上下文（模型侧锚点，每轮一次）
#     PreToolUse 的 stdout → 只给用户看，实测不进模型上下文
#   三条铁律见脚本头部：永不拦截 / Bash 提示节流 15 分钟 / 除状态文件外只读。
#   settings.json 只做**幂等追加**，不覆盖既有 hooks；失败不阻断安装（只提示）。
if [ "$DRY" = 0 ] && [ -f "$ROOT/hooks/next_anchor.py" ] && [ "$SCOPE" != "capability" ]; then
  # guard_cmd.py 是 next_anchor 的 import 依赖（工具级硬拦截，v0.8.55 起），
  # 少装一个 = 钩子 import 失败 = 静默失去拦截，故两个必须同装。
  # stop_guard.py（v0.8.56 起）独立挂 Stop 事件，B-13 完成态凭落点。
  # task_wait_guard.py（v0.8.79 起）挂 PreToolUse·TaskOutput，防会话 block=true 轮询死等
  #（真源 docs/防卡死检查单.md；fail-open 设计，闸故障不锁会话）。
  # agent_turns_guard.py（v0.8.80 起，本轮 matcher 收窄）挂 PreToolUse·Agent，
  # 派子代理强制带 max_turns；matcher 不含 Task，避免把记账工具路由进来误拦（病15 第21例）。
  if mkdir -p "$HOME/.codebuddy/hooks" 2>/dev/null \
     && cp "$ROOT/hooks/next_anchor.py" "$HOME/.codebuddy/hooks/next_anchor.py" \
     && cp "$ROOT/hooks/guard_cmd.py" "$HOME/.codebuddy/hooks/guard_cmd.py" \
     && cp "$ROOT/hooks/stop_guard.py" "$HOME/.codebuddy/hooks/stop_guard.py" \
     && cp "$ROOT/hooks/task_wait_guard.py" "$HOME/.codebuddy/hooks/task_wait_guard.py" \
     && cp "$ROOT/hooks/agent_turns_guard.py" "$HOME/.codebuddy/hooks/agent_turns_guard.py" \
     && cp "$ROOT/hooks/parallel_guard.py" "$HOME/.codebuddy/hooks/parallel_guard.py" \
     && cp "$ROOT/hooks/hook_heartbeat.py" "$HOME/.codebuddy/hooks/hook_heartbeat.py" \
     && chmod +x "$HOME/.codebuddy/hooks/next_anchor.py" "$HOME/.codebuddy/hooks/guard_cmd.py" "$HOME/.codebuddy/hooks/stop_guard.py" "$HOME/.codebuddy/hooks/task_wait_guard.py" "$HOME/.codebuddy/hooks/agent_turns_guard.py" "$HOME/.codebuddy/hooks/parallel_guard.py" "$HOME/.codebuddy/hooks/hook_heartbeat.py"; then
    python3 - "$HOME/.codebuddy/settings.json" "$HOME/.codebuddy/hooks/next_anchor.py" "$HOME/.codebuddy/hooks/stop_guard.py" "$HOME/.codebuddy/hooks/task_wait_guard.py" "$HOME/.codebuddy/hooks/agent_turns_guard.py" "$HOME/.codebuddy/hooks/parallel_guard.py" <<'PY' 2>/dev/null \
      && echo " · 钩子已装：next_anchor.py（锚点注入 + PreToolUse 提示）、guard_cmd.py（G1–G4 硬拦截）、stop_guard.py（B-13 完成凭落点，Stop 拽回）、task_wait_guard.py（等待闸：同任务第3次阻塞等待 deny，防轮询死等）、agent_turns_guard.py（子任务时限闸：派 Agent 缺 max_turns deny）、parallel_guard.py（B-04 并行闸：PreToolUse·Bash 连续单发达阈值 deny）、hook_heartbeat.py（钩子自证账：各硬拦钩拦截次数落账）——新会话生效" \
      || echo " ⚠ 锚点钩子脚本已复制，但 settings.json 合并失败——手动在 hooks.UserPromptSubmit 加 command"
import json, sys
p, script = sys.argv[1], sys.argv[2]
stop_script = sys.argv[3] if len(sys.argv) > 3 else ''
try:
    d = json.load(open(p, encoding='utf-8'))
except Exception:
    d = {}
d.setdefault('hooks', {})
d['hooks'].setdefault('PreToolUse', [])
changed = False
cmds = [h.get('command', '') for e in d['hooks']['PreToolUse'] for h in e.get('hooks', [])]
if not any('next_anchor.py' in c for c in cmds):
    d['hooks']['PreToolUse'].append({
        'matcher': 'Bash',
        'hooks': [{'type': 'command', 'command': 'python3 ' + script}],
    })
    changed = True
# v0.8.60（B-05）：同一脚本再挂一条 Write|Edit——matcher 不同即两条独立注册，
# 用于「写仓内凭据文件」的硬拦截。不能合并成 matcher='Bash|Write|Edit'：
# 老机器上那条已存在，改成合并式要迁移，且锚点提示会在每次 Edit 时白跑一遍。
_has_write = any('next_anchor.py' in h.get('command', '') and 'Write' in str(e.get('matcher', ''))
                 for e in d['hooks']['PreToolUse'] for h in e.get('hooks', []))
if not _has_write:
    d['hooks']['PreToolUse'].append({
        'matcher': 'Write|Edit',
        'hooks': [{'type': 'command', 'command': 'python3 ' + script, 'timeout': 10}],
    })
    changed = True
d['hooks'].setdefault('UserPromptSubmit', [])
cmds2 = [h.get('command', '') for e in d['hooks']['UserPromptSubmit'] for h in e.get('hooks', [])]
if not any('next_anchor.py' in c for c in cmds2):
    d['hooks']['UserPromptSubmit'].append({
        'hooks': [{'type': 'command', 'command': 'python3 ' + script, 'timeout': 10}],
    })
    changed = True
if changed:
    json.dump(d, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)

# Stop 事件：B-13 完成态凭落点（v0.8.56）
if stop_script:
    d.setdefault('hooks', {}).setdefault('Stop', [])
    cmds3 = [h.get('command', '') for e in d['hooks']['Stop'] for h in e.get('hooks', [])]
    if not any('stop_guard.py' in c for c in cmds3):
        d['hooks']['Stop'].append({
            'hooks': [{'type': 'command', 'command': 'python3 ' + stop_script, 'timeout': 10}],
        })
        json.dump(d, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)

# 等待闸：PreToolUse·TaskOutput（v0.8.79 防卡死，真源 docs/防卡死检查单.md）
# 子任务时限闸：PreToolUse·Agent（v0.8.80 起，本轮由 Agent|Task 收窄，病15 第21例）
# 独立 matcher 注册（同 B-05 先例：matcher 不同即两条独立注册，不合并防老机器迁移断裂）
task_guard = sys.argv[4] if len(sys.argv) > 4 else ''
if task_guard:
    d.setdefault('hooks', {}).setdefault('PreToolUse', [])
    cmds4 = [h.get('command', '') for e in d['hooks']['PreToolUse'] for h in e.get('hooks', [])]
    if not any('task_wait_guard.py' in c for c in cmds4):
        d['hooks']['PreToolUse'].append({
            'matcher': 'TaskOutput',
            'hooks': [{'type': 'command', 'command': 'python3 ' + task_guard, 'timeout': 10}],
        })
        json.dump(d, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)

agent_guard = sys.argv[5] if len(sys.argv) > 5 else ''
if agent_guard:
    d.setdefault('hooks', {}).setdefault('PreToolUse', [])
    pre = d['hooks']['PreToolUse']
    hits = [e for e in pre if any('agent_turns_guard.py' in h.get('command', '')
                                  for h in e.get('hooks', []))]
    if not hits:
        pre.append({
            'matcher': 'Agent',
            'hooks': [{'type': 'command', 'command': 'python3 ' + agent_guard, 'timeout': 10}],
        })
        json.dump(d, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    else:
        # 病15 第21例迁移：老机器注册的是 Agent|Task（误伤记账工具），
        # 重装时把它的 matcher 纠正为 Agent——幂等，仅当不符才写。
        for e in hits:
            if e.get('matcher') != 'Agent':
                e['matcher'] = 'Agent'
                json.dump(d, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)

# 并行纪律闸：PreToolUse·Bash（v0.8.88 C 步 / B-04，真源 hooks/parallel_guard.py）
# 独立 matcher='Bash' 注册（与 next_anchor 的 Bash 条目平行：同一 matcher 可挂多个 hook，
# 平台按数组顺序执行；不合并进 next_anchor 的 command，避免两者耦合、单独排障困难）。
# fail-open：钩子读不到 transcript/批次时自行放行，缺锁/异常也不阻塞调用方。
parallel_guard = sys.argv[6] if len(sys.argv) > 6 else ''
if parallel_guard:
    d.setdefault('hooks', {}).setdefault('PreToolUse', [])
    pre = d['hooks']['PreToolUse']
    has = any('parallel_guard.py' in h.get('command', '')
              for e in pre for h in e.get('hooks', []))
    if not has:
        pre.append({
            'matcher': 'Bash',
            'hooks': [{'type': 'command', 'command': 'python3 ' + parallel_guard, 'timeout': 10}],
        })
        json.dump(d, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
sys.exit(0)
PY
  else
    echo " ⚠ 锚点钩子未装（~/.codebuddy/hooks 不可写）"
  fi
fi

echo
# ★ H4（v0.8.20 工程H）：安装闸。没有这一步，"装好了"只是一句口头承诺。
#   capability 模式只装项目级、不碰用户级，全量 verify 必然红 → 明确跳过并说明，不静默。
if [ "$DRY" = 0 ]; then
  export VERIFY_PROJECT="$TARGET"
  if [ "$SCOPE" = "capability" ]; then
    echo " · 自检：capability 隔离模式，跳过用户级全量自检（按设计，非降级）"
  elif [ "${FRESH_SKIP_VERIFY:-0}" = "1" ]; then
    # 换机验证（gate_liveness.py --fresh）专用旁路：那一侧要证的是「装出来的钩子有没有牙」，
    # 不是仓级全量自检。全量自检在 clone 里跑 300s 起，会把换机验证本身拖死。
    # 仅在显式置位时跳过；不置位时行为与原版逐字相同，默认语义不变。
    echo " · 自检：FRESH_SKIP_VERIFY=1，跳过仓级全量自检（换机验证只验钩子，按设计非降级）"
  else
    _vlog="${TMPDIR:-/tmp}/_520_install_verify.log"
    echo " [装机自检] bash verify.sh --target $ROOT"
    if bash "$ROOT/verify.sh" --target "$ROOT" >"$_vlog" 2>&1; then
      echo " · 自检：全部通过（日志 $_vlog）"
    else
      _rc=$?
      echo " ✗ 自检未通过（rc=$_rc）——文件已落盘，但不可宣称安装成功"
      grep -E '✗' "$_vlog" 2>/dev/null | head -8 | sed 's/^/   /' || true
      echo "   完整日志：$_vlog；修好后重跑本脚本（幂等）"
      exit 1
    fi
  fi
fi

# v0.8.64 方案v3：新项目闭环——装完必验证 artifacts.json 分片被库务司纳入
# （机制原文：库务司扫描 ~/.codebuddy/skills/*/artifacts.json 自动纳入，加能力零改代码）。
if [ "$SCOPE" = "user" ] || [ "$SCOPE" = "full" ]; then
  if command -v python3 >/dev/null 2>&1; then
    _shard_n="$(python3 - <<'PYEOF'
import os, json, glob
n = 0
for p in glob.glob(os.path.expanduser('~/.codebuddy/skills/*/artifacts.json')):
    try:
        d = json.load(open(p))
        if isinstance(d, dict) and d.get('blueprint'):
            n += 1
    except Exception:
        pass
print(n)
PYEOF
)"
    if [ "${_shard_n:-0}" -ge 1 ]; then
      echo " 🧬 库房自举就绪：${_shard_n} 个技能分片已声明蓝图（520进化论产出自动跟随）"
      echo "    首次交付前可跑：python3 ~/.codebuddy/skills/space-hub/scripts/space_hub.py ensure --dry-run"
    else
      echo " ⚠️ 库房自举：未发现任何 artifacts.json 分片——产出将落「未归类」，请核对安装完整性"
    fi
  fi
fi

echo "════════════════════════════════════════════════════"
echo " ✅ 完成（mode=$SCOPE）。下一步："
echo "   1) 开【新会话】使规则/技能生效（会话启动时才加载）"
echo "   2) 手机端：App 无指令入口（2.8.0/2.9.1 实测），按 手机指令.md 走会话首条粘贴"
echo "   3) 测试：照 TEST.md 逐项验证（含路由实测）"
echo "════════════════════════════════════════════════════"
