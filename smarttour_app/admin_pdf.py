
import io
from datetime import datetime
from django.http import HttpResponse
from django.utils import timezone
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
)
from reportlab.pdfgen import canvas

from .pdf import init_pdf_fonts


class NumberedCanvas(canvas.Canvas):

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_decorations(num_pages)
            super().showPage()
        super().save()

    def draw_page_decorations(self, page_count):
        self.saveState()
        font_normal, _ = init_pdf_fonts()
        self.setFont(font_normal, 8)
        self.setFillColor(colors.HexColor('#6b7a72'))

        # Running footer: Left metadata & Right page numbering
        page_width, _ = self._pagesize
        self.drawString(36, 22, "SmartTour Admin Portal • Internal Administrative Report")
        page_text = f"Page {self._pageNumber} of {page_count}"
        self.drawRightString(page_width - 36, 22, page_text)

        # Thin divider line above footer
        self.setStrokeColor(colors.HexColor('#dbe5df'))
        self.setLineWidth(0.5)
        self.line(36, 32, page_width - 36, 32)
        self.restoreState()


def _get_base_styles():
    """Build typography and paragraph styles for table cell wrapping and headers."""
    font_normal, font_bold = init_pdf_fonts()
    styles = getSampleStyleSheet()

    header_title_style = ParagraphStyle(
        'AdminPdfTitle',
        parent=styles['Normal'],
        fontName=font_bold,
        fontSize=18,
        leading=22,
        textColor=colors.HexColor('#0f3d2e'),
    )

    report_subtitle_style = ParagraphStyle(
        'AdminPdfSubtitle',
        parent=styles['Normal'],
        fontName=font_bold,
        fontSize=12,
        leading=16,
        textColor=colors.HexColor('#c9a227'),
    )

    meta_style = ParagraphStyle(
        'AdminPdfMeta',
        parent=styles['Normal'],
        fontName=font_normal,
        fontSize=8.5,
        leading=12,
        textColor=colors.HexColor('#4a5550'),
    )

    th_style = ParagraphStyle(
        'AdminPdfTH',
        parent=styles['Normal'],
        fontName=font_bold,
        fontSize=8,
        leading=10,
        textColor=colors.white,
    )

    th_center_style = ParagraphStyle(
        'AdminPdfTHCenter',
        parent=th_style,
        alignment=1,  # Center
    )

    td_style = ParagraphStyle(
        'AdminPdfTD',
        parent=styles['Normal'],
        fontName=font_normal,
        fontSize=7.5,
        leading=9.5,
        textColor=colors.HexColor('#1c2420'),
    )

    td_center_style = ParagraphStyle(
        'AdminPdfTDCenter',
        parent=td_style,
        alignment=1,  # Center
    )

    td_bold_style = ParagraphStyle(
        'AdminPdfTDBold',
        parent=td_style,
        fontName=font_bold,
        textColor=colors.HexColor('#0f3d2e'),
    )

    return {
        'title': header_title_style,
        'subtitle': report_subtitle_style,
        'meta': meta_style,
        'th': th_style,
        'th_center': th_center_style,
        'td': td_style,
        'td_center': td_center_style,
        'td_bold': td_bold_style,
    }


def _build_pdf_header(report_title, record_count, user_name, styles, date_range_label=None):
    """Generate consistent branded header block for all exported admin tables."""
    now_str = timezone.now().strftime('%d %b %Y, %I:%M %p')
    elements = []

    # Title & Subtitle banner
    elements.append(Paragraph("SmartTour", styles['title']))
    elements.append(Spacer(1, 2))
    elements.append(Paragraph(f"{report_title} — Admin Table Data Export", styles['subtitle']))
    elements.append(Spacer(1, 6))

    # Meta bar info
    range_part = f"<b>Date Range:</b> {date_range_label} &nbsp;|&nbsp; " if date_range_label else ""
    meta_text = (
        f"<b>Generated:</b> {now_str} &nbsp;|&nbsp; "
        f"{range_part}"
        f"<b>Total Records:</b> {record_count} &nbsp;|&nbsp; "
        f"<b>Exported By:</b> {user_name or 'Admin User'} &nbsp;|&nbsp; "
        f"<b>Format:</b> Landscape A4"
    )
    elements.append(Paragraph(meta_text, styles['meta']))
    elements.append(Spacer(1, 6))

    # Divider bar
    elements.append(HRFlowable(
        width="100%",
        thickness=1.5,
        color=colors.HexColor('#0f3d2e'),
        spaceBefore=2,
        spaceAfter=10
    ))
    return elements


def _render_table_document(filename, report_title, record_count, user_name, headers, rows, col_widths, date_range_label=None):
    """Renders the document flowable list into an HttpResponse with repeated headers."""
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="{filename}"'

    # Landscape A4 size: 841.89 x 595.28 pt. Usable width ~ 770 pt.
    doc = SimpleDocTemplate(
        response,
        pagesize=landscape(A4),
        leftMargin=36,
        rightMargin=36,
        topMargin=36,
        bottomMargin=46,
    )

    styles = _get_base_styles()
    story = _build_pdf_header(report_title, record_count, user_name, styles, date_range_label=date_range_label)

    # Format table data
    table_data = [headers] + rows

    t = Table(
        table_data,
        colWidths=col_widths,
        repeatRows=1  # Repeat header row across all pages
    )

    t_style = [
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#0f3d2e')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ('LEFTPADDING', (0, 0), (-1, -1), 4),
        ('RIGHTPADDING', (0, 0), (-1, -1), 4),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#dbe5df')),
    ]

    # Alternating row background for visual contrast
    for i in range(1, len(table_data)):
        if i % 2 == 0:
            t_style.append(('BACKGROUND', (0, i), (-1, i), colors.HexColor('#f7faf8')))
        else:
            t_style.append(('BACKGROUND', (0, i), (-1, i), colors.white))

    t.setStyle(TableStyle(t_style))
    story.append(t)

    # Build document with custom canvas for page numbers
    doc.build(story, canvasmaker=NumberedCanvas)
    return response


# ==============================================================================
# Table-Specific Exporters
# ==============================================================================

def export_reviews_pdf(queryset, request=None, date_range_label=None):
    """Export Review model records currently selected in the admin table."""
    styles = _get_base_styles()
    user_name = request.user.username if request and request.user.is_authenticated else "Admin"
    ts = datetime.now().strftime('%Y%m%d_%H%M%S')
    filename = f"SmartTour_Reviews_{ts}.pdf"

    # Total usable width: ~770 pt
    headers = [
        Paragraph("#", styles['th_center']),
        Paragraph("User", styles['th']),
        Paragraph("Trip", styles['th']),
        Paragraph("Rating", styles['th_center']),
        Paragraph("Rec. Helpful", styles['th_center']),
        Paragraph("Itin. Rating", styles['th_center']),
        Paragraph("Would Reuse", styles['th_center']),
        Paragraph("Date", styles['th']),
        Paragraph("Review Comment", styles['th']),
    ]
    col_widths = [26, 75, 110, 48, 62, 60, 56, 68, 265]

    rows = []
    for idx, r in enumerate(queryset, 1):
        trip_title = r.trip.title if r.trip else "—"
        rating_str = f"{r.rating}/5" if r.rating else "—"
        rec_str = f"{r.recommendation_helpful}/5" if r.recommendation_helpful else "—"
        itin_str = f"{r.itinerary_rating}/5" if r.itinerary_rating else "—"
        reuse_str = "Yes" if r.would_use_again else "No"
        date_str = r.created_at.strftime('%d %b %Y') if r.created_at else "—"
        comment_str = r.comment if r.comment else "—"

        rows.append([
            Paragraph(str(idx), styles['td_center']),
            Paragraph(r.user.username, styles['td_bold']),
            Paragraph(trip_title, styles['td']),
            Paragraph(rating_str, styles['td_center']),
            Paragraph(rec_str, styles['td_center']),
            Paragraph(itin_str, styles['td_center']),
            Paragraph(reuse_str, styles['td_center']),
            Paragraph(date_str, styles['td']),
            Paragraph(comment_str, styles['td']),
        ])

    return _render_table_document(
        filename=filename,
        report_title="Reviews",
        record_count=queryset.count(),
        user_name=user_name,
        headers=headers,
        rows=rows,
        col_widths=col_widths,
        date_range_label=date_range_label,
    )


def export_user_profiles_pdf(queryset, request=None, date_range_label=None):
    """Export UserProfile model records currently selected in the admin table."""
    styles = _get_base_styles()
    user_name = request.user.username if request and request.user.is_authenticated else "Admin"
    ts = datetime.now().strftime('%Y%m%d_%H%M%S')
    filename = f"SmartTour_UserProfiles_{ts}.pdf"

    headers = [
        Paragraph("#", styles['th_center']),
        Paragraph("Username", styles['th']),
        Paragraph("Full Name", styles['th']),
        Paragraph("Email Address", styles['th']),
        Paragraph("Phone", styles['th']),
        Paragraph("Active", styles['th_center']),
        Paragraph("User Bio", styles['th']),
    ]
    col_widths = [28, 90, 110, 145, 85, 45, 267]

    rows = []
    for idx, p in enumerate(queryset, 1):
        username = p.user.username if p.user else "—"
        email = p.user.email if p.user and p.user.email else "—"
        full_name = p.full_name if p.full_name else "—"
        phone = p.phone if p.phone else "—"
        active_str = "Yes" if p.user and p.user.is_active else "No"
        bio = p.bio if p.bio else "—"

        rows.append([
            Paragraph(str(idx), styles['td_center']),
            Paragraph(username, styles['td_bold']),
            Paragraph(full_name, styles['td']),
            Paragraph(email, styles['td']),
            Paragraph(phone, styles['td']),
            Paragraph(active_str, styles['td_center']),
            Paragraph(bio, styles['td']),
        ])

    return _render_table_document(
        filename=filename,
        report_title="User Profiles",
        record_count=queryset.count(),
        user_name=user_name,
        headers=headers,
        rows=rows,
        col_widths=col_widths,
        date_range_label=date_range_label,
    )


def export_user_preferences_pdf(queryset, request=None, date_range_label=None):
    """Export UserPreference model records currently selected in the admin table."""
    styles = _get_base_styles()
    user_name = request.user.username if request and request.user.is_authenticated else "Admin"
    ts = datetime.now().strftime('%Y%m%d_%H%M%S')
    filename = f"SmartTour_UserPreferences_{ts}.pdf"

    headers = [
        Paragraph("#", styles['th_center']),
        Paragraph("User", styles['th']),
        Paragraph("Travel Type", styles['th']),
        Paragraph("Budget", styles['th']),
        Paragraph("Days", styles['th_center']),
        Paragraph("Interests", styles['th']),
        Paragraph("Food", styles['th']),
        Paragraph("Cuisines", styles['th']),
        Paragraph("Hotel Star", styles['th_center']),
        Paragraph("Hotel Budget", styles['th']),
        Paragraph("Transport", styles['th']),
        Paragraph("Dining", styles['th_center']),
    ]
    # Total: ~770 pt
    col_widths = [24, 70, 56, 55, 34, 118, 55, 105, 52, 65, 76, 60]

    rows = []
    for idx, pref in enumerate(queryset, 1):
        username = pref.user.username if pref.user else "—"
        travel_type = pref.get_travel_type_display() if hasattr(pref, 'get_travel_type_display') else pref.travel_type
        budget_str = f"Rs. {pref.budget:,.0f}" if pref.budget is not None else "—"
        days_str = str(pref.preferred_days) if pref.preferred_days else "—"
        interests = pref.interests if pref.interests else "—"
        food_pref = pref.get_food_preference_display() if hasattr(pref, 'get_food_preference_display') else pref.food_preference
        cuisines = pref.cuisine_preference if pref.cuisine_preference else "—"
        hotel_star = f"{pref.hotel_star_preference} Star" if pref.hotel_star_preference else "—"
        hotel_budget = pref.get_hotel_budget_display() if hasattr(pref, 'get_hotel_budget_display') else pref.hotel_budget
        transport = pref.get_transport_preference_display() if hasattr(pref, 'get_transport_preference_display') else pref.transport_preference
        restaurant_budget = pref.get_restaurant_budget_display() if hasattr(pref, 'get_restaurant_budget_display') else (pref.restaurant_budget or "—")

        rows.append([
            Paragraph(str(idx), styles['td_center']),
            Paragraph(username, styles['td_bold']),
            Paragraph(str(travel_type), styles['td']),
            Paragraph(budget_str, styles['td']),
            Paragraph(days_str, styles['td_center']),
            Paragraph(interests, styles['td']),
            Paragraph(str(food_pref), styles['td']),
            Paragraph(cuisines, styles['td']),
            Paragraph(hotel_star, styles['td_center']),
            Paragraph(str(hotel_budget), styles['td']),
            Paragraph(str(transport), styles['td']),
            Paragraph(restaurant_budget, styles['td_center']),
        ])

    return _render_table_document(
        filename=filename,
        report_title="User Preferences",
        record_count=queryset.count(),
        user_name=user_name,
        headers=headers,
        rows=rows,
        col_widths=col_widths,
        date_range_label=date_range_label,
    )


def export_trips_pdf(queryset, request=None, date_range_label=None):
    """Export Trip model records currently selected in the admin table."""
    styles = _get_base_styles()
    user_name = request.user.username if request and request.user.is_authenticated else "Admin"
    ts = datetime.now().strftime('%Y%m%d_%H%M%S')
    filename = f"SmartTour_Trips_{ts}.pdf"

    headers = [
        Paragraph("#", styles['th_center']),
        Paragraph("Trip Title", styles['th']),
        Paragraph("User", styles['th']),
        Paragraph("Destination", styles['th']),
        Paragraph("Days", styles['th_center']),
        Paragraph("Travelers", styles['th_center']),
        Paragraph("Budget", styles['th']),
        Paragraph("Est. Cost", styles['th']),
        Paragraph("Hotel", styles['th']),
        Paragraph("Status", styles['th_center']),
        Paragraph("Created Date", styles['th']),
    ]
    # Total: ~770 pt
    col_widths = [26, 124, 68, 90, 36, 46, 64, 64, 112, 58, 82]

    rows = []
    for idx, t in enumerate(queryset, 1):
        username = t.user.username if t.user else "—"
        dest_name = t.destination.name if t.destination else "—"
        budget_str = f"Rs. {t.budget:,.0f}" if t.budget is not None else "—"
        est_str = f"Rs. {t.estimated_cost:,.0f}" if t.estimated_cost is not None else "—"
        hotel_name = t.selected_hotel.name if t.selected_hotel else "—"
        status_str = t.get_status_display() if hasattr(t, 'get_status_display') else t.status
        created_str = t.created_at.strftime('%d %b %Y') if t.created_at else "—"

        rows.append([
            Paragraph(str(idx), styles['td_center']),
            Paragraph(t.title, styles['td_bold']),
            Paragraph(username, styles['td']),
            Paragraph(dest_name, styles['td']),
            Paragraph(str(t.days), styles['td_center']),
            Paragraph(str(t.travelers), styles['td_center']),
            Paragraph(budget_str, styles['td']),
            Paragraph(est_str, styles['td']),
            Paragraph(hotel_name, styles['td']),
            Paragraph(str(status_str), styles['td_center']),
            Paragraph(created_str, styles['td']),
        ])

    return _render_table_document(
        filename=filename,
        report_title="Trips",
        record_count=queryset.count(),
        user_name=user_name,
        headers=headers,
        rows=rows,
        col_widths=col_widths,
        date_range_label=date_range_label,
    )
