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

    # 单次遍历：发现文件 + 解析变更文件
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

    # 合并事件
    if force:
        all_events = new_events
    else:
        # 去重策略：按 composite key 合并旧缓存 + 新解析结果
        seen: set[tuple[str, str, str, str]] = set()
        deduped: list[SkillEvent] = []
        for e in old_events + new_events:
            dedup_key = (e.skill_name, e.source.value, e.timestamp, e.session_id)
            if dedup_key not in seen:
                seen.add(dedup_key)
                deduped.append(e)
        all_events = deduped

    save_events_cache(all_events)
    save_scan_state(scan_state)
    logger.info("Scanned %d events from %d files", len(all_events), len(current_files))
    return all_events
