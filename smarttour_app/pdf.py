
import os
from django.http import HttpResponse
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable, KeepTogether
)
from reportlab.lib.enums import TA_CENTER
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont



_FONTS_INITIALIZED = False
_PDF_FONT = 'Helvetica'
_PDF_FONT_BOLD = 'Helvetica-Bold'

PRICE_RANGE_PDF_MAP = {
    '$': 'Budget - ₹',
    '$$': 'Moderate - ₹₹',
    '$$$': 'Premium - ₹₹₹',
}

FOOD_COST_PER_PERSON_MAP = {
    '$': 250,
    '$$': 400,
    '$$$': 700,
}


def init_pdf_fonts():

    global _FONTS_INITIALIZED, _PDF_FONT, _PDF_FONT_BOLD
    if _FONTS_INITIALIZED:
        return _PDF_FONT, _PDF_FONT_BOLD

    if 'SmartTourSans' in pdfmetrics.getRegisteredFontNames():
        _PDF_FONT = 'SmartTourSans'
        _PDF_FONT_BOLD = 'SmartTourSans-Bold'
        _FONTS_INITIALIZED = True
        return _PDF_FONT, _PDF_FONT_BOLD

    win_dir = os.environ.get('WINDIR', 'C:\\Windows')
    win_fonts = os.path.join(win_dir, 'Fonts')

    candidates = [
        # Windows system fonts (Arial, Segoe UI, Calibri)
        (os.path.join(win_fonts, 'arial.ttf'), os.path.join(win_fonts, 'arialbd.ttf')),
        (os.path.join(win_fonts, 'segoeui.ttf'), os.path.join(win_fonts, 'segoeuib.ttf')),
        (os.path.join(win_fonts, 'calibri.ttf'), os.path.join(win_fonts, 'calibrib.ttf')),
        # Linux / container fonts
        ('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'),
        ('/usr/share/fonts/TTF/DejaVuSans.ttf', '/usr/share/fonts/TTF/DejaVuSans-Bold.ttf'),
        ('/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf', '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf'),
        # macOS system fonts
        ('/Library/Fonts/Arial.ttf', '/Library/Fonts/Arial Bold.ttf'),
    ]

    for reg_path, bold_path in candidates:
        if os.path.exists(reg_path):
            try:
                pdfmetrics.registerFont(TTFont('SmartTourSans', reg_path))
                if os.path.exists(bold_path):
                    pdfmetrics.registerFont(TTFont('SmartTourSans-Bold', bold_path))
                else:
                    pdfmetrics.registerFont(TTFont('SmartTourSans-Bold', reg_path))
                pdfmetrics.registerFontFamily(
                    'SmartTourSans',
                    normal='SmartTourSans',
                    bold='SmartTourSans-Bold',
                )
                _PDF_FONT = 'SmartTourSans'
                _PDF_FONT_BOLD = 'SmartTourSans-Bold'
                _FONTS_INITIALIZED = True
                return _PDF_FONT, _PDF_FONT_BOLD
            except Exception:
                continue

    _FONTS_INITIALIZED = True
    return _PDF_FONT, _PDF_FONT_BOLD


def get_pdf_price_range(price_range):

    if not price_range:
        return '—'
    return PRICE_RANGE_PDF_MAP.get(price_range, price_range)


def generate_trip_pdf(trip, trip_places=None, trip_restaurants=None):

    if trip_places is None:
        trip_places = trip.selected_places.all().order_by('day_number', 'order')
    if trip_restaurants is None:
        trip_restaurants = trip.selected_restaurants.all()

    font_normal, font_bold = init_pdf_fonts()

    response = HttpResponse(content_type='application/pdf')
    safe_name = trip.title.replace(' ', '_').replace('/', '_')
    response['Content-Disposition'] = f'attachment; filename="SmartTour_{safe_name}.pdf"'

    # Standard A4: 21.0 x 29.7 cm; printable width = 21.0 - 4.0 = 17.0 cm
    doc = SimpleDocTemplate(
        response,
        pagesize=A4,
        rightMargin=2 * cm,
        leftMargin=2 * cm,
        topMargin=2 * cm,
        bottomMargin=2 * cm,
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Title'],
        fontName=font_bold,
        fontSize=22,
        leading=26,
        textColor=colors.HexColor('#1a6b4c'),
        alignment=TA_CENTER,
        spaceAfter=4,
    )
    subtitle_style = ParagraphStyle(
        'CustomSubtitle',
        parent=styles['Normal'],
        fontName=font_normal,
        fontSize=11,
        leading=14,
        textColor=colors.HexColor('#666666'),
        alignment=TA_CENTER,
        spaceAfter=14,
    )
    heading_style = ParagraphStyle(
        'CustomHeading',
        parent=styles['Heading2'],
        fontName=font_bold,
        fontSize=13,
        leading=17,
        textColor=colors.HexColor('#1a6b4c'),
        spaceBefore=14,
        spaceAfter=6,
        keepWithNext=True,
    )
    day_heading_style = ParagraphStyle(
        'DayHeading',
        parent=styles['Normal'],
        fontName=font_bold,
        fontSize=11,
        leading=14,
        textColor=colors.HexColor('#2e7d32'),
        spaceBefore=8,
        spaceAfter=4,
        keepWithNext=True,
    )
    body_style = ParagraphStyle(
        'CustomBody',
        parent=styles['Normal'],
        fontName=font_normal,
        fontSize=9,
        leading=12,
        textColor=colors.HexColor('#222222'),
    )
    th_style = ParagraphStyle(
        'PdfTH',
        fontName=font_bold,
        fontSize=9,
        leading=12,
        textColor=colors.white,
    )
    td_style = ParagraphStyle(
        'PdfTD',
        fontName=font_normal,
        fontSize=8.5,
        leading=11,
        textColor=colors.HexColor('#222222'),
    )
    td_bold_style = ParagraphStyle(
        'PdfTDBold',
        parent=td_style,
        fontName=font_bold,
    )

    elements = []

    # 1. Document Branding Header
    elements.append(Paragraph('SmartTour', title_style))
    elements.append(Paragraph('Discover. Plan. Explore.', subtitle_style))
    elements.append(HRFlowable(width='100%', color=colors.HexColor('#1a6b4c'), thickness=2))
    elements.append(Spacer(1, 14))

    # 2. Trip Summary Section (Total width: 17.0 cm)
    summary_data = [
        [Paragraph('Traveler', td_bold_style), Paragraph(trip.user.first_name or trip.user.username, td_style)],
    ]
    if trip.source:
        summary_data.append([Paragraph('Starting From (Source)', td_bold_style), Paragraph(trip.source, td_style)])
    summary_data.extend([
        [Paragraph('Destination', td_bold_style), Paragraph(trip.destination.name if trip.destination else 'N/A', td_style)],
        [Paragraph('Duration', td_bold_style), Paragraph(f'{trip.days} days', td_style)],
        [Paragraph('Travelers', td_bold_style), Paragraph(str(trip.travelers), td_style)],
        [Paragraph('Budget', td_bold_style), Paragraph(f'Rs. {trip.budget:,.0f}', td_style)],
        [Paragraph('Estimated Cost', td_bold_style), Paragraph(f'Rs. {trip.estimated_cost:,.0f}', td_style)],
        [Paragraph('Status', td_bold_style), Paragraph(trip.get_status_display(), td_style)],
    ])

    summary_table = Table(summary_data, colWidths=[5 * cm, 12 * cm])
    summary_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#e8f5e9')),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#cccccc')),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('LEFTPADDING', (0, 0), (-1, -1), 8),
        ('RIGHTPADDING', (0, 0), (-1, -1), 8),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
    ]))
    elements.append(KeepTogether([
        Paragraph(f'Trip Plan: {trip.title}', heading_style),
        summary_table,
    ]))
    elements.append(Spacer(1, 12))

    # 3. Transportation Table (Route | Mode | Cost; Total width: 17.0 cm)
    if trip.source and trip.destination:
        route_text = f"{trip.source} → {trip.destination.name}"
    elif trip.destination:
        route_text = trip.destination.name
    else:
        route_text = trip.source or "N/A"

    mode_text = trip.get_transportation_type_display() or "N/A"
    cost_text = f"Rs. {trip.transport_cost:,.0f}" if trip.transport_cost else "Free / N/A"

    trans_data = [
        [
            Paragraph('Route', th_style),
            Paragraph('Mode', th_style),
            Paragraph('Cost', th_style),
        ],
        [
            Paragraph(route_text, td_style),
            Paragraph(mode_text, td_style),
            Paragraph(cost_text, td_style),
        ],
    ]
    trans_table = Table(trans_data, colWidths=[9 * cm, 4.5 * cm, 3.5 * cm])
    trans_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1a6b4c')),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#cccccc')),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('LEFTPADDING', (0, 0), (-1, -1), 8),
        ('RIGHTPADDING', (0, 0), (-1, -1), 8),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
    ]))
    elements.append(KeepTogether([
        Paragraph('Transportation', heading_style),
        trans_table,
    ]))
    elements.append(Spacer(1, 12))

    # 4. Hotel Recommendation Section (Total width: 17.0 cm)
    if trip.selected_hotel:
        hotel = trip.selected_hotel
        hotel_data = [
            [Paragraph('Hotel', td_bold_style), Paragraph(hotel.name, td_style)],
            [Paragraph('Star Rating', td_bold_style), Paragraph(f'{hotel.star_rating} Star', td_style)],
            [Paragraph('Guest Rating', td_bold_style), Paragraph(f'{hotel.rating}/5', td_style)],
            [Paragraph('Price/Night', td_bold_style), Paragraph(f'Rs. {hotel.price_per_night:,.0f}', td_style)],
            [Paragraph('Amenities', td_bold_style), Paragraph(hotel.amenities or 'Standard amenities', td_style)],
        ]
        hotel_table = Table(hotel_data, colWidths=[5 * cm, 12 * cm])
        hotel_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#f8faf9')),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#cccccc')),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('LEFTPADDING', (0, 0), (-1, -1), 8),
            ('RIGHTPADDING', (0, 0), (-1, -1), 8),
            ('TOPPADDING', (0, 0), (-1, -1), 5),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
        ]))
        elements.append(KeepTogether([
            Paragraph('Hotel Recommendation', heading_style),
            hotel_table,
        ]))
        elements.append(Spacer(1, 12))

    # 5. Restaurant Recommendations Table (Total width: 17.0 cm)
    if trip_restaurants:
        rest_data = [
            [
                Paragraph('Restaurant', th_style),
                Paragraph('Cuisine', th_style),
                Paragraph('Food Type', th_style),
                Paragraph('Price Range', th_style),
                Paragraph('Rating', th_style),
            ]
        ]
        for tr in trip_restaurants:
            r = tr.restaurant
            p_display = get_pdf_price_range(r.price_range)
            rest_data.append([
                Paragraph(r.name, td_bold_style),
                Paragraph(r.cuisine or '—', td_style),
                Paragraph(r.get_food_type_display(), td_style),
                Paragraph(p_display, td_style),
                Paragraph(f'{r.rating}/5', td_style),
            ])

        rest_table = Table(
            rest_data,
            colWidths=[4.5 * cm, 4.5 * cm, 2.6 * cm, 3.4 * cm, 2.0 * cm],
            repeatRows=1,
        )
        rest_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1a6b4c')),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#cccccc')),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f5f5f5')]),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('LEFTPADDING', (0, 0), (-1, -1), 6),
            ('RIGHTPADDING', (0, 0), (-1, -1), 6),
            ('TOPPADDING', (0, 0), (-1, -1), 5),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
        ]))

        if len(trip_restaurants) <= 5:
            elements.append(KeepTogether([
                Paragraph('Restaurant Recommendations', heading_style),
                rest_table,
            ]))
        else:
            elements.append(Paragraph('Restaurant Recommendations', heading_style))
            elements.append(rest_table)
        elements.append(Spacer(1, 12))

    # 6. Day-wise Itinerary Tables (Total width: 17.0 cm)
    days_dict = {}
    for tp in trip_places:
        if tp.day_number not in days_dict:
            days_dict[tp.day_number] = []
        days_dict[tp.day_number].append(tp)

    if not days_dict:
        elements.append(KeepTogether([
            Paragraph('Day-wise Itinerary', heading_style),
            Paragraph('No itinerary attractions saved.', body_style),
        ]))
        elements.append(Spacer(1, 12))
    else:
        first_day = True
        for day_num in sorted(days_dict.keys()):
            day_heading = Paragraph(f'<b>Day {day_num}</b>', day_heading_style)
            itin_data = [
                [
                    Paragraph('Time', th_style),
                    Paragraph('Attraction', th_style),
                    Paragraph('Category', th_style),
                    Paragraph('Entry Fee', th_style),
                ]
            ]
            for tp in days_dict[day_num]:
                itin_data.append([
                    Paragraph(tp.visit_time or '—', td_style),
                    Paragraph(tp.place.name, td_bold_style),
                    Paragraph(tp.place.get_category_display(), td_style),
                    Paragraph(f'Rs. {tp.place.entry_fee:,.0f}' if tp.place.entry_fee else 'Free', td_style),
                ])

            itin_table = Table(
                itin_data,
                colWidths=[3 * cm, 6 * cm, 4.5 * cm, 3.5 * cm],
                repeatRows=1,
            )
            itin_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1a6b4c')),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#cccccc')),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f5f5f5')]),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('LEFTPADDING', (0, 0), (-1, -1), 6),
                ('RIGHTPADDING', (0, 0), (-1, -1), 6),
                ('TOPPADDING', (0, 0), (-1, -1), 5),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
            ]))

            if first_day:
                # Keep section heading 'Day-wise Itinerary' together with Day 1
                elements.append(KeepTogether([
                    Paragraph('Day-wise Itinerary', heading_style),
                    day_heading,
                    itin_table,
                ]))
                first_day = False
            else:
                if len(days_dict[day_num]) <= 5:
                    elements.append(KeepTogether([day_heading, itin_table]))
                else:
                    elements.append(day_heading)
                    elements.append(itin_table)
            elements.append(Spacer(1, 8))

    # 7. Budget Breakdown Section (Total width: 17.0 cm)
    nights = max(trip.days - 1, 1)
    hotel_cost = float(trip.selected_hotel.price_per_night) * nights if trip.selected_hotel else 0
    transport_cost = float(trip.transport_cost)
    entry_fees = sum(float(tp.place.entry_fee) for tp in trip_places) * trip.travelers
    food_per_person = FOOD_COST_PER_PERSON_MAP.get(trip.restaurant_budget, 400)
    food_cost = food_per_person * trip.travelers * trip.days
    misc_cost = 300 * trip.travelers * trip.days
    calculated_total = hotel_cost + food_cost + transport_cost + entry_fees + misc_cost
    estimated_total = float(trip.estimated_cost) if float(trip.estimated_cost) > 0 else calculated_total

    budget_data = [
        [Paragraph('Category', th_style), Paragraph('Amount (Rs.)', th_style)],
        [Paragraph('Hotel', td_style), Paragraph(f'{hotel_cost:,.0f}', td_style)],
        [Paragraph('Food', td_style), Paragraph(f'{food_cost:,.0f}', td_style)],
        [Paragraph('Transportation', td_style), Paragraph(f'{transport_cost:,.0f}', td_style)],
        [Paragraph('Entry Fees', td_style), Paragraph(f'{entry_fees:,.0f}', td_style)],
        [Paragraph('Miscellaneous', td_style), Paragraph(f'{misc_cost:,.0f}', td_style)],
        [Paragraph('Estimated Total', td_bold_style), Paragraph(f'{estimated_total:,.0f}', td_bold_style)],
        [Paragraph('Your Budget', td_bold_style), Paragraph(f'{float(trip.budget):,.0f}', td_bold_style)],
    ]

    if estimated_total > float(trip.budget):
        over = estimated_total - float(trip.budget)
        budget_data.append([Paragraph('Over Budget', td_bold_style), Paragraph(f'{over:,.0f}', td_bold_style)])
    else:
        remaining = float(trip.budget) - estimated_total
        budget_data.append([Paragraph('Remaining', td_bold_style), Paragraph(f'{remaining:,.0f}', td_bold_style)])

    budget_table = Table(budget_data, colWidths=[8.5 * cm, 8.5 * cm])
    budget_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1a6b4c')),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#cccccc')),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f5f5f5')]),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('LEFTPADDING', (0, 0), (-1, -1), 8),
        ('RIGHTPADDING', (0, 0), (-1, -1), 8),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
    ]))
    elements.append(KeepTogether([
        Paragraph('Budget Breakdown', heading_style),
        budget_table,
    ]))

    # 8. Important Notes Block
    notes_p = Paragraph(
        '<b>Important Notes:</b><br/>'
        '1. All prices and travel estimates are approximate and may vary.<br/>'
        '2. SmartTour does not process hotel, restaurant or transportation bookings.<br/>'
        '3. Please check availability and current prices before your trip.<br/>'
        '4. Opening hours may change seasonally - verify before visiting.<br/>'
        '5. Generated by SmartTour - Tourism Recommendation & Trip Planning System.',
        ParagraphStyle(
            'Notes',
            parent=body_style,
            fontName=font_normal,
            fontSize=8.5,
            leading=12,
            textColor=colors.HexColor('#666666'),
        )
    )
    elements.append(Spacer(1, 14))
    elements.append(KeepTogether([
        HRFlowable(width='100%', color=colors.HexColor('#cccccc'), thickness=1),
        Spacer(1, 8),
        notes_p,
    ]))

    doc.build(elements)
    return response
