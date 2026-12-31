"""XLSX and Persian PDF asset register exports."""
from __future__ import annotations
from datetime import datetime
from pathlib import Path
import html, sqlite3, os

HEADERS = [
    "کد اموال","نام تجهیز","دسته‌بندی","محل استقرار","تحویل‌گیرنده",
    "وضعیت","سلامت فیزیکی","شماره سریال","تاریخ خرید","قیمت خرید (ریال)",
    "تأمین‌کننده","شماره سفارش","پایان گارانتی","منبع اعتبار","عمر مفید (ماه)"
]


ENGLISH_VALUES = {
    "فعال":"Active", "در تعمیر":"Under Repair", "نیازمند رسیدگی":"Needs Attention",
    "سالم":"Good", "فرسوده":"Worn", "نیازمند بررسی":"Inspection Required",
    "نیازمند تعمیر":"Repair Required", "نیازمند سرویس":"Service Required",
    "آزمایشگاهی":"Laboratory", "اداری و دفتری":"Office & Administration",
    "تجهیزات آموزشی":"Educational Equipment", "تجهیزات شبکه":"Networking Equipment",
    "تجهیزات رایانه‌ای":"Computers & Peripherals", "تجهیزات رایانه\u200cای":"Computers & Peripherals",
    "رایانه و تجهیزات جانبی":"Computers & Peripherals", "سایر":"Other",
    "صوتی و تصویری":"Audio & Video",
    "آزمایشگاه رایانه":"Computer Lab", "انبار":"Warehouse", "مدیریت":"Administration",
    "کارگاه":"Workshop", "کتابخانه":"Library", "کلاس درس":"Classroom",
    "رایانه رومیزی آزمایشگاه ۱":"Laboratory Desktop Computer 1",
    "رایانه رومیزی آزمایشگاه ۲":"Laboratory Desktop Computer 2",
    "لپ‌تاپ معاون آموزشی":"Academic Deputy Laptop", "لپ\u200cتاپ معاون آموزشی":"Academic Deputy Laptop",
    "سرور مرکزی مدرسه":"School Core Server", "سوئیچ شبکه طبقه اول":"First-Floor Network Switch",
    "روتر اصلی شبکه":"Main Network Router", "ویدئو پروژکتور کلاس ۱۰۱":"Classroom 101 Projector",
    "ویدئو پروژکتور کارگاه":"Workshop Projector", "میکروسکوپ نوری ۱":"Optical Microscope 1",
    "میکروسکوپ نوری ۲":"Optical Microscope 2", "پرینتر واحد اداری":"Office Printer",
    "دستگاه UPS اتاق سرور":"Server Room UPS", "میز کارگاه برق":"Electrical Workshop Bench",
    "مولتی‌متر دیجیتال":"Digital Multimeter", "مولتی\u200cمتر دیجیتال":"Digital Multimeter",
    "دوربین مداربسته ورودی":"Entrance CCTV Camera", "تبلت آموزشی":"Educational Tablet",
    "اسکنر کتابخانه":"Library Scanner", "دستگاه تهویه کارگاه":"Workshop Air Conditioner",
    "رایانه کتابخانه":"Library Computer", "تخته هوشمند کلاس ۲۰۲":"Interactive Whiteboard - Classroom 202",
    "مسئول آزمایشگاه رایانه":"Computer Lab Manager", "معاون آموزشی":"Academic Deputy",
    "علی رضایی":"Ali Rezaei", "حسین کریمی":"Hossein Karimi",
    "مهدی احمدی":"Mehdi Ahmadi", "رضا محمدی":"Reza Mohammadi",
    "مدیر اصلی سامانه":"System Administrator",
    "دبیر کلاس ۱۰۱":"Classroom 101 Teacher", "مسئول کارگاه":"Workshop Manager",
    "مسئول آزمایشگاه علوم":"Science Lab Manager", "کارشناس فناوری":"IT Specialist",
    "کارشناس اداری":"Administrative Specialist", "هنرجویان کارگاه برق":"Electrical Workshop Students",
    "مربی کارگاه برق":"Electrical Workshop Instructor", "حراست":"Security",
    "امانت تجهیزات آموزشی":"Educational Equipment Loan", "مسئول تأسیسات":"Facilities Manager",
    "دبیر کلاس ۲۰۲":"Classroom 202 Teacher", "کتابدار":"Librarian",
    "کارمند":"Employee", "معلم":"Teacher", "هنرجو":"Student",
    "قبول":"Pass", "مردود":"Fail", "در انتظار":"Pending", "تأیید شده":"Approved",
    "تایید شده":"Approved", "رد شده":"Rejected", "امانت":"On Loan",
    "بازگشته":"Returned", "لغو شده":"Cancelled", "رزرو":"Reserved",
    "نیازمند پیگیری":"Follow-up Required", "مستقر":"Assigned",
}

def _english_value(value):
    if value is None: return ""
    text=str(value)
    translated=ENGLISH_VALUES.get(text.strip())
    if translated is not None: return text.replace(text.strip(),translated)
    digits=str.maketrans("۰۱۲۳۴۵۶۷۸۹","0123456789")
    return text.translate(digits)


def _rows(db_path):
    c=sqlite3.connect(db_path,timeout=10)
    try:
        return c.execute("""SELECT a.asset_code,a.name,COALESCE(cat.name,''),COALESCE(loc.name,''),
          COALESCE(a.assigned_to,''),COALESCE(a.status,''),COALESCE(a.condition,''),
          COALESCE(a.serial_number,''),COALESCE(a.purchase_date,''),COALESCE(a.purchase_price,0),
          COALESCE(a.supplier,''),COALESCE(a.purchase_order,''),COALESCE(a.warranty_expiry,''),
          COALESCE(a.funding_source,''),COALESCE(a.expected_life_months,0)
          FROM assets a LEFT JOIN categories cat ON cat.id=a.category_id
          LEFT JOIN locations loc ON loc.id=a.location_id
          WHERE a.archived=0 ORDER BY a.asset_code""").fetchall()
    finally:
        c.close()

def _target(out_dir, suffix):
    folder=Path(out_dir);folder.mkdir(parents=True,exist_ok=True);folder.chmod(0o700)
    path=folder/("EduAsset-Asset-Register-"+datetime.now().strftime("%Y%m%d-%H%M%S-%f")+"."+suffix)
    return path

def export_xlsx(db_path, out_dir, language="fa"):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Border, Side, Alignment
    from openpyxl.utils import get_column_letter
    rows=_rows(db_path); path=_target(out_dir,"xlsx")
    en=str(language).lower().startswith("en")
    headers_en=["Asset Code","Asset Name","Category","Location","Assigned To","Status","Physical Condition","Serial Number","Purchase Date","Purchase Price (USD)","Vendor","Purchase Order","Warranty Expiry","Funding Source","Useful Life (Months)"]
    headers=headers_en if en else HEADERS
    wb=Workbook(); ws=wb.active; ws.title="Asset Register" if en else "فهرست تجهیزات"; ws.sheet_view.rightToLeft=not en
    ws.merge_cells(start_row=1,start_column=1,end_row=1,end_column=len(HEADERS))
    ws.cell(1,1,"Educational Asset Register" if en else "گزارش جامع شناسنامه تجهیزات آموزشی")
    ws.cell(1,1).font=Font(name="Arial" if en else "Vazirmatn",size=15,bold=True,color="FFFFFF")
    ws.cell(1,1).fill=PatternFill("solid",fgColor="312E81")
    ws.cell(1,1).alignment=Alignment(horizontal="center",vertical="center")
    ws.row_dimensions[1].height=30
    ws.cell(2,1,("Report generated: " if en else "زمان تهیه گزارش: ")+datetime.now().strftime("%Y-%m-%d %H:%M"))
    ws.cell(2,1).font=Font(name="Arial" if en else "Vazirmatn",size=9,italic=True,color="64748B")
    for col,h in enumerate(headers,1):
        cell=ws.cell(3,col,h);cell.font=Font(name="Arial" if en else "Vazirmatn",bold=True,color="FFFFFF",size=10)
        cell.fill=PatternFill("solid",fgColor="4F46E5")
        cell.alignment=Alignment(horizontal="center",vertical="center",wrap_text=True)
    for r_idx,row in enumerate(rows,4):
        for c_idx,value in enumerate(row,1):
            if en: value=_english_value(value)
            if en and c_idx==10 and value not in (None,""):
                try: value=float(value)
                except (TypeError,ValueError): pass
            cell=ws.cell(r_idx,c_idx,value)
            cell.font=Font(name="Arial" if en else "Vazirmatn",size=9,color="0F172A")
            cell.alignment=Alignment(horizontal="left" if en else "right",vertical="center",wrap_text=True)
            if r_idx%2==0: cell.fill=PatternFill("solid",fgColor="F8FAFC")
            cell.border=Border(bottom=Side(style="hair",color="E2E8F0"))
            if c_idx==10: cell.number_format='$#,##0.00' if en else '#,##0'
    widths=[19,30,22,22,22,16,18,22,16,22,24,20,16,20,18]
    for i,w in enumerate(widths,1): ws.column_dimensions[get_column_letter(i)].width=w
    ws.freeze_panes="A4";ws.auto_filter.ref=f"A3:{get_column_letter(len(HEADERS))}{max(3,len(rows)+3)}"
    ws.sheet_properties.pageSetUpPr.fitToPage=True
    ws.page_setup.orientation="landscape";ws.page_setup.paperSize=ws.PAPERSIZE_A3
    ws.page_setup.fitToWidth=1;ws.page_setup.fitToHeight=0
    ws.print_title_rows="1:3";ws.sheet_view.showGridLines=False
    summary=wb.create_sheet("Summary" if en else "خلاصه");summary.sheet_view.rightToLeft=not en
    summary.append(["Metric","Value"] if en else ["شاخص","مقدار"])
    summary.append(["Active assets in register" if en else "تعداد تجهیزات فعال در دفتر",len(rows)])
    summary.append(["Total purchase value (USD)" if en else "جمع ارزش خرید (ریال)",sum(float(r[9] or 0) for r in rows)])
    summary.append(["Assets with serial numbers" if en else "تجهیزات دارای شماره سریال",sum(bool(r[7]) for r in rows)])
    summary.append(["Assets with recorded warranty" if en else "تجهیزات دارای گارانتی ثبت‌شده",sum(bool(r[12]) for r in rows)])
    for row in summary.iter_rows():
        for cell in row:
            cell.font=Font(name="Arial" if en else "Vazirmatn",bold=(cell.row==1),size=10,color="FFFFFF" if cell.row==1 else "0F172A")
            if cell.row==1: cell.fill=PatternFill("solid",fgColor="4F46E5")
            cell.alignment=Alignment(horizontal="left" if en else "right")
    summary.column_dimensions["A"].width=36;summary.column_dimensions["B"].width=24
    wb.save(path);path.chmod(0o600)
    return path

def export_pdf(db_path, out_dir, language="fa"):
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A3, landscape
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.enums import TA_RIGHT, TA_CENTER
    from reportlab.lib.units import mm
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
    import arabic_reshaper
    from bidi.algorithm import get_display
    rows=_rows(db_path);path=_target(out_dir,"pdf"); en=str(language).lower().startswith("en")
    if en:
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.enums import TA_CENTER
        from reportlab.lib.units import mm
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
        from reportlab.pdfbase import pdfmetrics
        from reportlab.pdfbase.ttfonts import TTFont
        font_path=Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
        font_name="EduAssetEnglish"
        if font_path.is_file() and font_name not in pdfmetrics.getRegisteredFontNames(): pdfmetrics.registerFont(TTFont(font_name,str(font_path)))
        if font_name not in pdfmetrics.getRegisteredFontNames(): font_name="Helvetica"
        styles=getSampleStyleSheet()
        title=ParagraphStyle("EduTitleEN",parent=styles["Title"],fontName=font_name,fontSize=16,alignment=TA_CENTER,textColor=colors.HexColor("#312E81"))
        normal=ParagraphStyle("EduNormalEN",parent=styles["Normal"],fontName=font_name,fontSize=8,leading=11)
        head=ParagraphStyle("EduHeadEN",parent=normal,textColor=colors.white,alignment=TA_CENTER)
        doc=SimpleDocTemplate(str(path),pagesize=landscape(A3),rightMargin=12*mm,leftMargin=12*mm,topMargin=12*mm,bottomMargin=14*mm,title="Educational Asset Register",author="EduAsset")
        story=[Paragraph("Educational Asset Register",title),Spacer(1,3*mm),Paragraph("Report generated: "+datetime.now().strftime("%Y-%m-%d %H:%M")+" | Assets: "+str(len(rows)),normal),Spacer(1,4*mm)]
        selected=[0,1,2,3,4,5,6,9,12]
        headers=["Asset Code","Asset Name","Category","Location","Assigned To","Status","Condition","Purchase Price (USD)","Warranty Expiry"]
        data=[[Paragraph(html.escape(x),head) for x in headers]]
        for row in rows:
            values=[_english_value(row[i]) for i in selected]
            try: values[7]="$"+format(float(row[9] or 0),",.2f")
            except (TypeError,ValueError): pass
            data.append([Paragraph(html.escape(str(v if v is not None else "")),normal) for v in values])
        widths=[27*mm,48*mm,34*mm,34*mm,34*mm,22*mm,24*mm,32*mm,27*mm]
        table=Table(data,colWidths=widths,repeatRows=1,hAlign="LEFT")
        table.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor("#4F46E5")),("GRID",(0,0),(-1,-1),0.25,colors.HexColor("#CBD5E1")),("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,colors.HexColor("#F8FAFC")]),("VALIGN",(0,0),(-1,-1),"MIDDLE"),("ALIGN",(0,0),(-1,-1),"LEFT")]))
        story.append(table)
        def footer(canvas,document):
            canvas.saveState();canvas.setFont(font_name,8);canvas.setFillColor(colors.HexColor("#64748B"));canvas.drawRightString(document.pagesize[0]-12*mm,7*mm,"EduAsset | Page "+str(document.page));canvas.restoreState()
        doc.build(story,onFirstPage=footer,onLaterPages=footer);path.chmod(0o600);return path
    font_candidates=[
      Path("/usr/share/fonts/truetype/noto/NotoNaskhArabic-Regular.ttf"),
      Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")]
    font=next((x for x in font_candidates if x.is_file()),None)
    if not font: raise RuntimeError("فونت فارسی مناسب برای ساخت PDF پیدا نشد.")
    font_name="EduAssetPersian"
    if font_name not in pdfmetrics.getRegisteredFontNames(): pdfmetrics.registerFont(TTFont(font_name,str(font)))
    latin_font=Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
    latin_name="EduAssetLatin"
    if latin_font.is_file() and latin_name not in pdfmetrics.getRegisteredFontNames():
        pdfmetrics.registerFont(TTFont(latin_name,str(latin_font)))
    def rtl(value):
        raw=html.escape(str(value if value is not None else ""))
        try:return get_display(arabic_reshaper.reshape(raw))
        except Exception:return raw
    styles=getSampleStyleSheet()
    title=ParagraphStyle("EduTitle",parent=styles["Title"],fontName=font_name,fontSize=16,leading=22,alignment=TA_CENTER,textColor=colors.HexColor("#312E81"))
    small=ParagraphStyle("EduSmall",parent=styles["Normal"],fontName=font_name,fontSize=8,leading=11,alignment=TA_RIGHT)
    header=ParagraphStyle("EduHeader",parent=small,fontSize=8,textColor=colors.white,alignment=TA_CENTER)
    cell=ParagraphStyle("EduCell",parent=small,fontSize=7,leading=9)
    codecell=ParagraphStyle("EduCodeCell",parent=cell,fontName=latin_name if latin_font.is_file() else font_name,alignment=TA_CENTER)
    doc=SimpleDocTemplate(str(path),pagesize=landscape(A3),rightMargin=12*mm,leftMargin=12*mm,topMargin=12*mm,bottomMargin=14*mm,title="گزارش جامع تجهیزات EduAsset",author="EduAsset")
    story=[Paragraph(rtl("گزارش جامع شناسنامه تجهیزات آموزشی"),title),Spacer(1,3*mm),
           Paragraph(rtl("زمان تهیه: "+datetime.now().strftime("%Y-%m-%d %H:%M")+"  |  تعداد تجهیزات: "+str(len(rows))),small),Spacer(1,4*mm)]
    # ReportLab lays columns left-to-right; reverse them so the first Persian field appears on the right.
    selected=[0,1,2,3,4,5,6,9,12]
    headers=["کد اموال","نام تجهیز","دسته‌بندی","محل استقرار","تحویل‌گیرنده","وضعیت","سلامت","قیمت خرید (ریال)","پایان گارانتی"]
    data=[[Paragraph(rtl(x),header) for x in reversed(headers)]]
    for row in rows:
        vals=[row[i] for i in selected]
        cells=[]
        for idx,value in enumerate(reversed(vals)):
            if idx==len(vals)-1 and latin_font.is_file():
                cells.append(Paragraph(html.escape(str(value or '')),codecell))
            else:
                cells.append(Paragraph(rtl(value),cell))
        data.append(cells)
    widths=[34*mm,48*mm,34*mm,34*mm,34*mm,22*mm,24*mm,32*mm,27*mm]
    table=Table(data,colWidths=list(reversed(widths)),repeatRows=1,hAlign="RIGHT")
    table.setStyle(TableStyle([
      ("BACKGROUND",(0,0),(-1,0),colors.HexColor("#4F46E5")),
      ("TEXTCOLOR",(0,0),(-1,0),colors.white),
      ("GRID",(0,0),(-1,-1),0.25,colors.HexColor("#CBD5E1")),
      ("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,colors.HexColor("#F8FAFC")]),
      ("VALIGN",(0,0),(-1,-1),"MIDDLE"),
      ("ALIGN",(0,0),(-1,-1),"RIGHT"),
      ("LEFTPADDING",(0,0),(-1,-1),4),("RIGHTPADDING",(0,0),(-1,-1),4),
      ("TOPPADDING",(0,0),(-1,-1),5),("BOTTOMPADDING",(0,0),(-1,-1),5)
    ]))
    story.append(table)
    def footer(canvas,document):
        canvas.saveState();canvas.setFont(font_name,8);canvas.setFillColor(colors.HexColor("#64748B"))
        canvas.drawRightString(document.pagesize[0]-12*mm,7*mm,rtl("EduAsset · صفحه "+str(document.page)))
        canvas.restoreState()
    doc.build(story,onFirstPage=footer,onLaterPages=footer)
    path.chmod(0o600)
    return path
