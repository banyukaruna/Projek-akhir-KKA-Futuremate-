"""Framework-independent helpers for task and dashboard progress."""

from __future__ import annotations

from datetime import date


def sinkronkan_status_selesai(items, jadwal) -> None:
    """Keep task completion and its generated study sessions in sync."""
    sessions_by_item = {}
    for session in jadwal:
        key = (session.get("judul"), session.get("mapel"), session.get("jenis"))
        sessions_by_item.setdefault(key, []).append(session)

    for item in items:
        key = (item.judul, item.mapel, item.jenis())
        sessions = sessions_by_item.get(key, [])
        if not sessions:
            continue
        if item.selesai:
            for session in sessions:
                session["selesai"] = True
        elif all(session.get("selesai", False) for session in sessions):
            item.tandai_selesai()


def ringkasan_aktivitas(murid, hari_ini: date | None = None) -> tuple[int, int, list]:
    """Return all-activity counts and the deadline-sorted active agenda."""
    seluruh_aktivitas = murid.items
    total = len(seluruh_aktivitas)
    selesai = sum(1 for item in seluruh_aktivitas if item.selesai)
    agenda = sorted(
        (
            (item.deadline, item.judul, item.mapel, item.jenis(), item)
            for item in murid.item_aktif(hari_ini)
        ),
        key=lambda data: (data[0], data[1].casefold()),
    )
    return total, selesai, agenda
