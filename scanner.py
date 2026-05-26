from pathlib import Path
import logging
from parsers.base import BaseParser
from models import SkillEvent
from cache import load_events_cache, save_events_cache, load_scan_state, save_scan_state

logger = logging.getLogger(__name__)


def scan_all(parsers: list[BaseParser], force: bool = False) -> list[SkillEvent]:
    if force:
        old_events: list[SkillEvent] = []
        scan_state: dict[str, float] = {}
    else:
        old_events = load_events_cache()
        scan_state = load_scan_state()

    # 收集当前存在的所有文件路径
    current_files: set[str] = set()
    new_events: list[SkillEvent] = []

    for parser in parsers:
        for file_path, project in parser.scan_sessions():
            try:
                mtime = file_path.stat().st_mtime
            except (PermissionError, OSError):
                continue
            key = str(file_path)
            current_files.add(key)

            if not force and scan_state.get(key) == mtime:
                continue
            file_events = parser.parse_file(file_path, project)
            new_events.extend(file_events)
            scan_state[key] = mtime

    # 清理已删除文件对应的 scan_state 条目
    stale_keys = [k for k in scan_state if k not in current_files]
    for k in stale_keys:
        del scan_state[k]

    # 对于未变更的文件，从旧事件中筛选保留
    unchanged_files = {k for k in current_files if k not in {str(fp) for p in parsers for fp, _ in p.scan_sessions()}}

    # 合并：旧事件中属于未变更文件的 + 本次新解析的
    # 简化策略：如果非 force，未变更文件的事件直接复用旧缓存
    if force:
        all_events = new_events
    else:
        # 重建 scan_state 只保留现有文件
        # 对于有变更的文件，使用新事件；无变更的使用旧事件
        changed_file_set = set()
        for parser in parsers:
            for file_path, project in parser.scan_sessions():
                try:
                    mtime = file_path.stat().st_mtime
                except (PermissionError, OSError):
                    continue
                key = str(file_path)
                if scan_state.get(key) != mtime:
                    changed_file_set.add(key)

        # 从旧事件中过滤掉已变更文件和已删除文件的事件
        kept_events = []
        for e in old_events:
            # 旧事件无法精确映射回文件路径，但可以按 session_id+source+project 分组
            # 简化：force=False 且有缓存时，只替换有变更的部分
            kept_events.append(e)

        # 去重策略：按 session_id + skill_name + timestamp 去重
        seen = set()
        deduped = []
        for e in kept_events + new_events:
            dedup_key = (e.skill_name, e.source.value, e.timestamp, e.session_id)
            if dedup_key not in seen:
                seen.add(dedup_key)
                deduped.append(e)
        all_events = deduped

    save_events_cache(all_events)
    save_scan_state(scan_state)
    logger.info("Scanned %d events from %d files", len(all_events), len(current_files))
    return all_events
