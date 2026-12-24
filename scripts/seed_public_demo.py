"""Generate a small rights-cleared synthetic annual report PDF demo under var/datasets/demo."""

from __future__ import annotations

from pathlib import Path

import fitz


def seed_demo(out_dir: Path = Path("var/datasets/demo")) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    pdf_path = out_dir / "Annual_Report_Demo.pdf"
    doc = fitz.open()
    p0 = doc.new_page(width=612, height=792)
    p0.insert_text((72, 120), "Demo Annual Report (Synthetic Public Fixture)", fontsize=18)
    p0.insert_text((72, 160), "Generated locally for pipeline verification only.", fontsize=12)

    p1 = doc.new_page(width=612, height=792)
    p1.insert_text((72, 60), "State Revenue FY2024 (INR crore)", fontsize=14)
    s1 = p1.new_shape()
    for y in (120, 155, 190):
        s1.draw_line((72, y), (420, y))
    for x in (72, 220, 420):
        s1.draw_line((x, 120), (x, 190))
    s1.finish(color=(0, 0, 0))
    s1.commit()
    p1.insert_text((82, 142), "State", fontsize=11)
    p1.insert_text((232, 142), "Revenue FY2024", fontsize=11)
    p1.insert_text((82, 177), "Punjab", fontsize=11)
    p1.insert_text((232, 177), "42", fontsize=11)
    p1.insert_text((72, 720), "1. Excludes returns", fontsize=9)

    p2 = doc.new_page(width=612, height=792)
    p2.insert_text((72, 60), "State Revenue FY2025 (INR crore)", fontsize=14)
    s2 = p2.new_shape()
    for y in (120, 155, 190):
        s2.draw_line((72, y), (420, y))
    for x in (72, 220, 420):
        s2.draw_line((x, 120), (x, 190))
    s2.finish(color=(0, 0, 0))
    s2.commit()
    p2.insert_text((82, 142), "State", fontsize=11)
    p2.insert_text((232, 142), "Revenue FY2025", fontsize=11)
    p2.insert_text((82, 177), "Punjab", fontsize=11)
    p2.insert_text((232, 177), "58", fontsize=11)
    p2.insert_text((72, 720), "1. Excludes returns", fontsize=9)
    p2.insert_text((520, 750), "1", fontsize=9)

    doc.save(str(pdf_path))
    doc.close()
    return pdf_path


if __name__ == "__main__":
    p = seed_demo()
    print(f"Created demo PDF at {p}")
