#!/usr/bin/env python3
"""Generate printable QR asset labels for EduAsset."""
from pathlib import Path
import sqlite3
import qrcode
import cairo
import gi
gi.require_version('Pango','1.0'); gi.require_version('PangoCairo','1.0')
from gi.repository import Pango, PangoCairo
ROOT=Path(__file__).resolve().parents[1]
DB=ROOT/'data'/'eduasset.sqlite'
OUT=ROOT/'data'/'labels'

def generate_label(asset_id:int)->Path:
    c=sqlite3.connect(DB); c.row_factory=sqlite3.Row
    row=c.execute('SELECT asset_code,name,tag_code FROM assets WHERE id=?',(asset_id,)).fetchone(); c.close()
    if not row: raise ValueError('تجهیز پیدا نشد')
    code=row['tag_code'] or row['asset_code']
    OUT.mkdir(parents=True,exist_ok=True)
    png=OUT/f'asset-{asset_id}.png'; pdf=OUT/f'asset-{asset_id}.pdf'
    qrcode.make(code).save(png)
    surface=cairo.PDFSurface(str(pdf),260,150); ctx=cairo.Context(surface)
    ctx.set_source_rgb(1,1,1);ctx.paint();ctx.set_source_rgb(.12,.16,.24);ctx.rectangle(5,5,250,140);ctx.stroke()
    img=cairo.ImageSurface.create_from_png(str(png));ctx.set_source_surface(img,12,25);ctx.paint()
    def line(y,text,size,bold=False):
        layout=PangoCairo.create_layout(ctx);layout.set_text(str(text),-1)
        layout.set_font_description(Pango.FontDescription(('Noto Sans Arabic Bold' if bold else 'Noto Sans Arabic')+f' {size}'))
        layout.set_width(150*Pango.SCALE);layout.set_alignment(Pango.Alignment.RIGHT)
        ctx.move_to(100,y);PangoCairo.show_layout(ctx,layout)
    line(22,'EduAsset',12,True);line(55,row['name'],10,True);line(82,row['asset_code'],10);line(108,code,8)
    surface.finish(); return pdf


def generate_labels(asset_ids):
    """Create one multi-page PDF containing labels for selected assets."""
    ids=[]
    for value in asset_ids:
        try: asset_id=int(value)
        except (TypeError,ValueError): continue
        if asset_id>0 and asset_id not in ids: ids.append(asset_id)
    if not ids: raise ValueError('حداقل یک تجهیز را انتخاب کنید.')
    if len(ids)>500: raise ValueError('در هر نوبت حداکثر ۵۰۰ برچسب قابل تولید است.')
    placeholders=','.join('?' for _ in ids)
    c=sqlite3.connect(DB); c.row_factory=sqlite3.Row
    rows=c.execute(f'SELECT id,asset_code,name,tag_code FROM assets WHERE archived=0 AND id IN ({placeholders}) ORDER BY asset_code',ids).fetchall(); c.close()
    if not rows: raise ValueError('تجهیز معتبری برای چاپ پیدا نشد.')
    OUT.mkdir(parents=True,exist_ok=True)
    from datetime import datetime
    pdf=OUT/f'eduasset-labels-{datetime.now():%Y%m%d-%H%M%S}.pdf'
    surface=cairo.PDFSurface(str(pdf),260,150)
    ctx=cairo.Context(surface)
    import tempfile
    with tempfile.TemporaryDirectory(prefix='eduasset-labels-') as tmp:
        for row in rows:
            code=row['tag_code'] or row['asset_code']
            png=Path(tmp)/f'{row["id"]}.png'; qrcode.make(code).save(png)
            ctx.set_source_rgb(1,1,1); ctx.paint(); ctx.set_source_rgb(.12,.16,.24); ctx.rectangle(5,5,250,140); ctx.stroke()
            img=cairo.ImageSurface.create_from_png(str(png)); ctx.set_source_surface(img,12,25); ctx.paint()
            def line(y,text,size,bold=False):
                layout=PangoCairo.create_layout(ctx); layout.set_text(str(text),-1)
                layout.set_font_description(Pango.FontDescription(('Noto Sans Arabic Bold' if bold else 'Noto Sans Arabic')+f' {size}'))
                layout.set_width(150*Pango.SCALE); layout.set_alignment(Pango.Alignment.RIGHT)
                ctx.move_to(100,y); PangoCairo.show_layout(ctx,layout)
            line(22,'EduAsset',12,True); line(55,row['name'],10,True); line(82,row['asset_code'],10); line(108,code,8)
            ctx.show_page()
    surface.finish(); pdf.chmod(0o600)
    return pdf, len(rows)
