import os
import logging
from datetime import datetime
from flask import Flask, render_template, request, flash, send_file, redirect, url_for
from flask_sqlalchemy import SQLAlchemy
from werkzeug.utils import secure_filename
from reportlab.lib.pagesizes import letter, A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
import tempfile
import uuid
from models import db, WorkshopConfig, Vehicle, CarBrand, CarModel, ServiceItem, Quotation

# Configure logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "dev-secret-key-change-in-production")

# Database configuration
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL')
app.config['SQLALCHEMY_ENGINE_OPTIONS'] = {
    "pool_recycle": 300,
    "pool_pre_ping": True,
}
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Initialize database
db.init_app(app)

# Configuration
UPLOAD_FOLDER = 'uploads'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'bmp', 'svg'}
MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB max file size

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = MAX_CONTENT_LENGTH

# Ensure upload directory exists
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

def allowed_file(filename):
    """Check if uploaded file has allowed extension."""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def populate_car_catalog():
    """Populate car brands and models with common Brazilian vehicles."""
    car_data = {
        'Toyota': ['Corolla', 'Camry', 'Prius', 'RAV4', 'Hilux', 'SW4', 'Yaris', 'Etios'],
        'Honda': ['Civic', 'Accord', 'CR-V', 'HR-V', 'Fit', 'City', 'WR-V'],
        'Ford': ['Ka', 'Fiesta', 'Focus', 'EcoSport', 'Edge', 'Ranger', 'Transit'],
        'Chevrolet': ['Onix', 'Prisma', 'Cruze', 'Equinox', 'Tracker', 'S10', 'Spin'],
        'Volkswagen': ['Gol', 'Voyage', 'Polo', 'Virtus', 'Jetta', 'Tiguan', 'Amarok'],
        'Fiat': ['Uno', 'Argo', 'Cronos', 'Toro', 'Strada', 'Ducato', 'Mobi'],
        'Hyundai': ['HB20', 'Creta', 'Tucson', 'Santa Fe', 'Azera', 'Veloster', 'ix35'],
        'Nissan': ['March', 'Versa', 'Sentra', 'Kicks', 'X-Trail', 'Frontier', 'Livina'],
        'Renault': ['Sandero', 'Logan', 'Duster', 'Captur', 'Kwid', 'Oroch', 'Master'],
        'Peugeot': ['208', '2008', '3008', '5008', 'Partner', 'Expert', 'Boxer'],
        'Jeep': ['Renegade', 'Compass', 'Commander', 'Wrangler', 'Grand Cherokee'],
        'BMW': ['Série 1', 'Série 3', 'Série 5', 'X1', 'X3', 'X5', 'X6'],
        'Mercedes-Benz': ['Classe A', 'Classe C', 'Classe E', 'GLA', 'GLC', 'GLE', 'Sprinter'],
        'Audi': ['A1', 'A3', 'A4', 'A6', 'Q3', 'Q5', 'Q7', 'Q8'],
        'Mitsubishi': ['Lancer', 'ASX', 'Outlander', 'Pajero', 'L200']
    }
    
    for brand_name, models in car_data.items():
        # Create brand
        brand = CarBrand(name=brand_name)
        db.session.add(brand)
        db.session.flush()  # Get the brand ID
        
        # Create models for this brand
        for model_name in models:
            model = CarModel(name=model_name, brand_id=brand.id)
            db.session.add(model)
    
    try:
        db.session.commit()
        logging.info("Car catalog populated successfully")
    except Exception as e:
        logging.error(f"Error populating car catalog: {e}")
        db.session.rollback()

# Create database tables
def initialize_database():
    """Initialize database and populate with default data."""
    db.create_all()
    
    # Populate car brands and models if empty
    if CarBrand.query.count() == 0:
        populate_car_catalog()

with app.app_context():
    initialize_database()

def generate_pdf_new_format(workshop_data, client_data, service_description, service_value, parts_list, total_parts_value, total_amount, logo_path=None, quotation_number=None):
    """Generate PDF in the new format matching the uploaded image."""
    try:
        # Create a temporary file
        temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.pdf')
        temp_filename = temp_file.name
        temp_file.close()
        
        # Create PDF document
        doc = SimpleDocTemplate(
            temp_filename,
            pagesize=letter,
            rightMargin=72,
            leftMargin=72,
            topMargin=72,
            bottomMargin=18
        )
        
        # Styles
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=18,
            spaceAfter=30,
            alignment=1  # Center
        )
        
        normal_style = styles['Normal']
        heading_style = ParagraphStyle(
            'CustomHeading',
            parent=styles['Heading2'],
            fontSize=12,
            spaceAfter=10,
            textColor=colors.black
        )

        # Build document content
        story = []
        
        # Header with logo and workshop info
        header_data = []
        if logo_path and os.path.exists(logo_path):
            try:
                logo = Image(logo_path, width=2*inch, height=1*inch)
                header_data.append([logo, f"""
                <b>{workshop_data['name']}</b><br/>
                CNPJ: {workshop_data['cnpj']}<br/>
                Tel: {workshop_data['phone']}<br/>
                {workshop_data['address']}
                """])
            except Exception as e:
                logging.error(f"Error loading logo: {e}")
                header_data.append(["", f"""
                <b>{workshop_data['name']}</b><br/>
                CNPJ: {workshop_data['cnpj']}<br/>
                Tel: {workshop_data['phone']}<br/>
                {workshop_data['address']}
                """])
        else:
            header_data.append(["", f"""
            <b>{workshop_data['name']}</b><br/>
            CNPJ: {workshop_data['cnpj']}<br/>
            Tel: {workshop_data['phone']}<br/>
            {workshop_data['address']}
            """])
        
        header_table = Table(header_data, colWidths=[2*inch, 4*inch])
        header_table.setStyle(TableStyle([
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('FONTSIZE', (1, 0), (1, 0), 10),
        ]))
        
        story.append(header_table)
        story.append(Spacer(1, 20))
        
        # Title
        story.append(Paragraph("ORÇAMENTO", title_style))
        if quotation_number:
            story.append(Paragraph(f"Nº {quotation_number}", styles['Normal']))
        story.append(Spacer(1, 20))
        
        # Client information
        story.append(Paragraph("DADOS DO CLIENTE", heading_style))
        
        client_info = f"""
        <b>Nome:</b> {client_data['name']}<br/>
        <b>Telefone:</b> {client_data['phone']}<br/>
        <b>Data do Orçamento:</b> {client_data['quote_date']}<br/>
        """
        story.append(Paragraph(client_info, normal_style))
        story.append(Spacer(1, 15))
        
        # Vehicle information
        story.append(Paragraph("DADOS DO VEÍCULO", heading_style))
        
        vehicle_info = f"""
        <b>Marca:</b> {client_data['car_brand']}<br/>
        <b>Modelo:</b> {client_data['car_model']}<br/>
        <b>Ano:</b> {client_data['car_year']}<br/>
        <b>Placa:</b> {client_data['license_plate']}<br/>
        """
        story.append(Paragraph(vehicle_info, normal_style))
        story.append(Spacer(1, 20))
        
        # Services Section (like in the image)
        story.append(Paragraph("Lista de Serviços (funilaria e pintura)", heading_style))
        
        if service_description:
            story.append(Paragraph(service_description, normal_style))
            story.append(Spacer(1, 10))
        
        # Service value table
        service_data = [
            ['Valor do Serviço (funilaria e pintura)', 'R$', f'{service_value:.2f}']
        ]
        
        service_table = Table(service_data, colWidths=[4*inch, 0.5*inch, 1.5*inch])
        service_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), colors.lightgrey),
            ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('ALIGN', (0, 0), (0, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ]))
        
        story.append(service_table)
        story.append(Spacer(1, 20))
        
        # Parts Section (like in the image)
        if parts_list:
            story.append(Paragraph("Lista de Peças com Preço", heading_style))
            
            # Parts table header
            parts_data = [['Quant.', 'Peça', 'Valor UNT', 'Valor Total']]
            
            # Add parts
            for part in parts_list:
                parts_data.append([
                    str(part['quantity']),
                    part['name'],
                    f"R$ {part['unit_price']:.2f}",
                    f"R$ {part['total_price']:.2f}"
                ])
            
            # Add total row
            parts_data.append([
                '', '', 'Total de Peças:', f"R$ {total_parts_value:.2f}"
            ])
            
            parts_table = Table(parts_data, colWidths=[0.8*inch, 3*inch, 1.1*inch, 1.1*inch])
            parts_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.lightgrey),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.black),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('ALIGN', (1, 1), (1, -2), 'LEFT'),  # Part names left aligned
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, -1), 9),
                ('GRID', (0, 0), (-1, -1), 1, colors.black),
                # Total row formatting
                ('BACKGROUND', (0, -1), (-1, -1), colors.lightgrey),
                ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
            ]))
            
            story.append(parts_table)
            story.append(Spacer(1, 20))
        
        # Grand Total (like in the image)
        total_data = [
            ['Total do Serviço (funilaria e pintura) + Peças', 'R$', f'{total_amount:.2f}']
        ]
        
        total_table = Table(total_data, colWidths=[4*inch, 0.5*inch, 1.5*inch])
        total_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), colors.black),
            ('TEXTCOLOR', (0, 0), (-1, -1), colors.white),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('ALIGN', (0, 0), (0, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 12),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ]))
        
        story.append(total_table)
        
        # Build PDF
        doc.build(story)
        
        return temp_filename
        
    except Exception as e:
        logging.error(f"Error generating PDF: {e}")
        raise


def generate_pdf(workshop_data, client_data, services, service_items, logo_path=None, quotation_number=None):
    """Generate PDF quotation using ReportLab."""
    try:
        # Create temporary file for PDF
        temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.pdf')
        doc = SimpleDocTemplate(temp_file.name, pagesize=A4)
        
        # Get styles
        styles = getSampleStyleSheet()
        
        # Custom styles
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=18,
            spaceAfter=30,
            alignment=TA_CENTER,
            textColor=colors.darkblue
        )
        
        heading_style = ParagraphStyle(
            'CustomHeading',
            parent=styles['Heading2'],
            fontSize=14,
            spaceAfter=12,
            textColor=colors.darkblue
        )
        
        normal_style = ParagraphStyle(
            'CustomNormal',
            parent=styles['Normal'],
            fontSize=10,
            spaceAfter=6
        )
        
        # Build document content
        story = []
        
        # Header with logo and workshop info
        header_data = []
        if logo_path and os.path.exists(logo_path):
            try:
                logo = Image(logo_path, width=2*inch, height=1*inch)
                header_data.append([logo, f"""
                <b>{workshop_data['name']}</b><br/>
                CNPJ: {workshop_data['cnpj']}<br/>
                Tel: {workshop_data['phone']}<br/>
                {workshop_data['address']}
                """])
            except Exception as e:
                logging.error(f"Error loading logo: {e}")
                header_data.append(["", f"""
                <b>{workshop_data['name']}</b><br/>
                CNPJ: {workshop_data['cnpj']}<br/>
                Tel: {workshop_data['phone']}<br/>
                {workshop_data['address']}
                """])
        else:
            header_data.append(["", f"""
            <b>{workshop_data['name']}</b><br/>
            CNPJ: {workshop_data['cnpj']}<br/>
            Tel: {workshop_data['phone']}<br/>
            {workshop_data['address']}
            """])
        
        header_table = Table(header_data, colWidths=[2*inch, 4*inch])
        header_table.setStyle(TableStyle([
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('FONTSIZE', (1, 0), (1, 0), 10),
        ]))
        
        story.append(header_table)
        story.append(Spacer(1, 20))
        
        # Title
        story.append(Paragraph("ORÇAMENTO", title_style))
        story.append(Spacer(1, 20))
        
        # Client information
        story.append(Paragraph("DADOS DO CLIENTE", heading_style))
        
        client_info = f"""
        <b>Nome:</b> {client_data['name']}<br/>
        <b>Telefone:</b> {client_data['phone']}<br/>
        <b>Data do Orçamento:</b> {client_data['quote_date']}<br/>
        """
        story.append(Paragraph(client_info, normal_style))
        story.append(Spacer(1, 15))
        
        # Vehicle information
        story.append(Paragraph("DADOS DO VEÍCULO", heading_style))
        
        vehicle_info = f"""
        <b>Marca:</b> {client_data['car_brand']}<br/>
        <b>Modelo:</b> {client_data['car_model']}<br/>
        <b>Ano:</b> {client_data['car_year']}<br/>
        <b>Placa:</b> {client_data['license_plate']}<br/>
        """
        story.append(Paragraph(vehicle_info, normal_style))
        story.append(Spacer(1, 20))
        
        # Services
        story.append(Paragraph("SERVIÇOS", heading_style))
        
        if service_items:
            # Create services table
            table_data = [['Item', 'Serviços', 'Peças', 'Mão de Obra', 'Total']]
            
            for i, item in enumerate(service_items, 1):
                table_data.append([
                    f"{i}. {item['description']}",
                    f"R$ {item['service_price']:.2f}",
                    f"R$ {item['parts_price']:.2f}",
                    f"R$ {item['labor_price']:.2f}",
                    f"R$ {item['total']:.2f}"
                ])
            
            # Add totals row
            total_service = sum(item['service_price'] for item in service_items)
            total_parts = sum(item['parts_price'] for item in service_items)
            total_labor = sum(item['labor_price'] for item in service_items)
            total_amount = total_service + total_parts + total_labor
            
            table_data.append([
                'TOTAL',
                f"R$ {total_service:.2f}",
                f"R$ {total_parts:.2f}",
                f"R$ {total_labor:.2f}",
                f"R$ {total_amount:.2f}"
            ])
            
            services_table = Table(table_data, colWidths=[3*inch, 1*inch, 1*inch, 1*inch, 1*inch])
            services_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.lightgrey),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.black),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('ALIGN', (0, 1), (0, -2), 'LEFT'),  # Description column left aligned
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 10),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, -1), (-1, -1), colors.lightblue),
                ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
                ('GRID', (0, 0), (-1, -1), 1, colors.black)
            ]))
            
            story.append(services_table)
        else:
            story.append(Paragraph("Nenhum serviço especificado.", normal_style))
        
        story.append(Spacer(1, 30))
        
        # Quotation number if provided
        if quotation_number:
            story.append(Paragraph(f"Orçamento: {quotation_number}", footer_style))
            story.append(Spacer(1, 10))
        
        # Footer
        footer_style = ParagraphStyle(
            'Footer',
            parent=styles['Normal'],
            fontSize=9,
            alignment=TA_CENTER,
            textColor=colors.grey
        )
        
        current_date = datetime.now().strftime("%d/%m/%Y às %H:%M")
        story.append(Paragraph(f"Orçamento emitido em {current_date}", footer_style))
        
        # Build PDF
        doc.build(story)
        return temp_file.name
        
    except Exception as e:
        logging.error(f"Error generating PDF: {e}")
        raise

@app.route('/', methods=['GET', 'POST'])
def index():
    """Main route for the quotation form."""
    # Get workshop configuration
    workshop_config = WorkshopConfig.query.first()
    vehicles = Vehicle.query.all()
    
    if request.method == 'POST':
        try:
            # Collect workshop data - use saved config if available
            if workshop_config:
                workshop_data = {
                    'name': workshop_config.name,
                    'cnpj': workshop_config.cnpj,
                    'phone': workshop_config.phone,
                    'address': workshop_config.address
                }
                # Use saved logo if available
                logo_path = None
                if workshop_config.logo_filename:
                    saved_logo_path = os.path.join(app.config['UPLOAD_FOLDER'], workshop_config.logo_filename)
                    if os.path.exists(saved_logo_path):
                        logo_path = saved_logo_path
            else:
                workshop_data = {
                    'name': request.form.get('workshop_name', '').strip(),
                    'cnpj': request.form.get('workshop_cnpj', '').strip(),
                    'phone': request.form.get('workshop_phone', '').strip(),
                    'address': request.form.get('workshop_address', '').strip()
                }
            
            # Collect client data
            vehicle_id = request.form.get('vehicle_id')
            if vehicle_id and vehicle_id != 'new':
                # Use existing vehicle
                vehicle = Vehicle.query.get(vehicle_id)
                client_data = {
                    'name': request.form.get('client_name', '').strip(),
                    'phone': request.form.get('client_phone', '').strip(),
                    'quote_date': request.form.get('quote_date', '').strip(),
                    'car_brand': vehicle.brand if vehicle else '',
                    'car_model': vehicle.model if vehicle else '',
                    'car_year': str(vehicle.year) if vehicle else '',
                    'license_plate': vehicle.license_plate if vehicle else ''
                }
            else:
                # Use new vehicle data
                client_data = {
                    'name': request.form.get('client_name', '').strip(),
                    'phone': request.form.get('client_phone', '').strip(),
                    'quote_date': request.form.get('quote_date', '').strip(),
                    'car_brand': request.form.get('car_brand', '').strip(),
                    'car_model': request.form.get('car_model', '').strip(),
                    'car_year': request.form.get('car_year', '').strip(),
                    'license_plate': request.form.get('license_plate', '').strip()
                }
                
                # Save new vehicle if all fields are provided
                if all([client_data['car_brand'], client_data['car_model'], 
                       client_data['car_year'], client_data['license_plate']]):
                    try:
                        # Check if vehicle already exists
                        existing_vehicle = Vehicle.query.filter_by(license_plate=client_data['license_plate']).first()
                        if not existing_vehicle:
                            new_vehicle = Vehicle()
                            new_vehicle.brand = client_data['car_brand']
                            new_vehicle.model = client_data['car_model']
                            new_vehicle.year = int(client_data['car_year'])
                            new_vehicle.license_plate = client_data['license_plate']
                            db.session.add(new_vehicle)
                            db.session.commit()
                    except Exception as e:
                        logging.warning(f"Could not save vehicle: {e}")
                        db.session.rollback()
            
            # Collect services (new format)
            service_description = request.form.get('service_description', '').strip()
            service_value = float(request.form.get('service_value', 0) or 0)
            
            # Collect parts
            part_quantities = request.form.getlist('part_quantity[]')
            part_names = request.form.getlist('part_name[]')
            part_unit_prices = request.form.getlist('part_unit_price[]')
            
            parts_list = []
            total_parts_value = 0
            
            for i in range(len(part_names)):
                if part_names[i].strip():  # Only process non-empty part names
                    quantity = int(part_quantities[i]) if i < len(part_quantities) and part_quantities[i] else 1
                    unit_price = float(part_unit_prices[i]) if i < len(part_unit_prices) and part_unit_prices[i] else 0
                    total_price = quantity * unit_price
                    
                    parts_list.append({
                        'quantity': quantity,
                        'name': part_names[i].strip(),
                        'unit_price': unit_price,
                        'total_price': total_price
                    })
                    total_parts_value += total_price
            
            # Validate required fields
            required_client = ['name', 'phone', 'quote_date', 'car_brand', 'car_model', 'car_year', 'license_plate']
            
            missing_fields = []
            # Only validate workshop data if no config is saved
            if not workshop_config:
                required_workshop = ['name', 'cnpj', 'phone', 'address']
                for field in required_workshop:
                    if not workshop_data[field]:
                        missing_fields.append(f"workshop_{field}")
            
            for field in required_client:
                if not client_data[field]:
                    missing_fields.append(f"client_{field}")
            
            if missing_fields:
                flash(f"Por favor, preencha todos os campos obrigatórios.", 'error')
                return render_template('form.html', workshop_config=workshop_config, vehicles=vehicles)
            
            # Handle logo upload only if no config exists
            if not workshop_config:
                logo_path = None
                if 'logo' in request.files:
                    file = request.files['logo']
                    if file and file.filename and file.filename != '' and allowed_file(file.filename):
                        filename = secure_filename(file.filename)
                        # Add unique identifier to prevent conflicts
                        unique_filename = f"{uuid.uuid4()}_{filename}"
                        logo_path = os.path.join(app.config['UPLOAD_FOLDER'], unique_filename)
                        file.save(logo_path)
            else:
                logo_path = None
            
            # Calculate total
            total_amount = service_value + total_parts_value
            
            # Save quotation to database
            quotation = Quotation()
            quotation.workshop_name = workshop_data['name']
            quotation.workshop_cnpj = workshop_data['cnpj']
            quotation.workshop_phone = workshop_data['phone']
            quotation.workshop_address = workshop_data['address']
            quotation.client_name = client_data['name']
            quotation.client_phone = client_data['phone']
            quotation.quote_date = datetime.strptime(client_data['quote_date'], '%Y-%m-%d').date()
            quotation.car_brand = client_data['car_brand']
            quotation.car_model = client_data['car_model']
            quotation.car_year = int(client_data['car_year'])
            quotation.license_plate = client_data['license_plate']
            
            # Set new format totals
            quotation.total_service = service_value
            quotation.total_parts = total_parts_value
            quotation.total_labor = 0  # No separate labor in new format
            quotation.total_amount = total_amount
            
            db.session.add(quotation)
            db.session.commit()
            
            # Save service item (main service)
            if service_description:
                service_item = ServiceItem()
                service_item.quotation_id = quotation.id
                service_item.description = service_description
                service_item.service_price = service_value
                service_item.parts_price = 0
                service_item.labor_price = 0
                service_item.total_price = service_value
                db.session.add(service_item)
            
            # Save parts as service items
            for part in parts_list:
                service_item = ServiceItem()
                service_item.quotation_id = quotation.id
                service_item.description = f"{part['quantity']}x {part['name']}"
                service_item.service_price = 0
                service_item.parts_price = part['total_price']
                service_item.labor_price = 0
                service_item.total_price = part['total_price']
                db.session.add(service_item)
            
            db.session.commit()
            
            # Generate PDF with new format
            pdf_path = generate_pdf_new_format(workshop_data, client_data, service_description, service_value, parts_list, total_parts_value, total_amount, logo_path, quotation.quotation_number)
            
            # Clean up logo file if it was uploaded
            if logo_path and os.path.exists(logo_path):
                try:
                    os.remove(logo_path)
                except Exception as e:
                    logging.warning(f"Could not remove logo file: {e}")
            
            # Send PDF file
            return send_file(
                pdf_path,
                as_attachment=True,
                download_name=f"orcamento_{quotation.quotation_number}_{client_data['name'].replace(' ', '_')}.pdf",
                mimetype='application/pdf'
            )
            
        except Exception as e:
            logging.error(f"Error processing form: {e}")
            flash('Erro ao gerar o orçamento. Tente novamente.', 'error')
            return render_template('form.html', workshop_config=workshop_config, vehicles=vehicles)
    
    return render_template('form.html', workshop_config=workshop_config, vehicles=vehicles)

@app.route('/config', methods=['GET', 'POST'])
def config():
    """Configuration page for workshop settings."""
    if request.method == 'POST':
        try:
            # Get or create workshop config
            workshop_config = WorkshopConfig.query.first()
            if not workshop_config:
                workshop_config = WorkshopConfig()
            
            # Update workshop data
            workshop_config.name = request.form.get('workshop_name', '').strip()
            workshop_config.cnpj = request.form.get('workshop_cnpj', '').strip()
            workshop_config.phone = request.form.get('workshop_phone', '').strip()
            workshop_config.address = request.form.get('workshop_address', '').strip()
            
            # Validate required fields
            if not all([workshop_config.name, workshop_config.cnpj, 
                       workshop_config.phone, workshop_config.address]):
                flash('Por favor, preencha todos os campos obrigatórios.', 'error')
                return render_template('config.html', workshop_config=workshop_config)
            
            # Handle logo upload
            if 'logo' in request.files:
                file = request.files['logo']
                if file and file.filename and file.filename != '' and allowed_file(file.filename):
                    # Remove old logo if exists
                    if workshop_config.logo_filename:
                        old_logo_path = os.path.join(app.config['UPLOAD_FOLDER'], workshop_config.logo_filename)
                        if os.path.exists(old_logo_path):
                            try:
                                os.remove(old_logo_path)
                            except Exception as e:
                                logging.warning(f"Could not remove old logo: {e}")
                    
                    # Save new logo
                    filename = secure_filename(file.filename)
                    unique_filename = f"logo_{uuid.uuid4()}_{filename}"
                    logo_path = os.path.join(app.config['UPLOAD_FOLDER'], unique_filename)
                    file.save(logo_path)
                    workshop_config.logo_filename = unique_filename
            
            # Save to database
            db.session.add(workshop_config)
            db.session.commit()
            
            flash('Configurações salvas com sucesso!', 'success')
            return redirect(url_for('config'))
            
        except Exception as e:
            logging.error(f"Error saving config: {e}")
            flash('Erro ao salvar configurações. Tente novamente.', 'error')
            db.session.rollback()
    
    # Get current config
    workshop_config = WorkshopConfig.query.first()
    return render_template('config.html', workshop_config=workshop_config)

@app.route('/vehicles', methods=['GET', 'POST'])
def vehicles():
    """Vehicle management page."""
    if request.method == 'POST':
        try:
            brand = request.form.get('car_brand', '').strip()
            model = request.form.get('car_model', '').strip()
            year = request.form.get('car_year', '').strip()
            license_plate = request.form.get('license_plate', '').strip()
            
            if not all([brand, model, year, license_plate]):
                flash('Por favor, preencha todos os campos.', 'error')
                return redirect(url_for('vehicles'))
            
            # Check if vehicle already exists
            existing_vehicle = Vehicle.query.filter_by(license_plate=license_plate).first()
            if existing_vehicle:
                flash('Já existe um veículo com esta placa.', 'error')
                return redirect(url_for('vehicles'))
            
            # Create new vehicle
            vehicle = Vehicle()
            vehicle.brand = brand
            vehicle.model = model
            vehicle.year = int(year)
            vehicle.license_plate = license_plate
            
            db.session.add(vehicle)
            db.session.commit()
            
            flash('Veículo adicionado com sucesso!', 'success')
            return redirect(url_for('vehicles'))
            
        except ValueError:
            flash('Ano deve ser um número válido.', 'error')
            return redirect(url_for('vehicles'))
        except Exception as e:
            logging.error(f"Error adding vehicle: {e}")
            flash('Erro ao adicionar veículo. Tente novamente.', 'error')
            db.session.rollback()
            return redirect(url_for('vehicles'))
    
    # Get all vehicles
    vehicles_list = Vehicle.query.order_by(Vehicle.created_at.desc()).all()
    return render_template('vehicles.html', vehicles=vehicles_list)

@app.route('/vehicles/delete/<int:vehicle_id>', methods=['POST'])
def delete_vehicle(vehicle_id):
    """Delete a vehicle."""
    try:
        vehicle = Vehicle.query.get_or_404(vehicle_id)
        db.session.delete(vehicle)
        db.session.commit()
        flash('Veículo removido com sucesso!', 'success')
    except Exception as e:
        logging.error(f"Error deleting vehicle: {e}")
        flash('Erro ao remover veículo.', 'error')
        db.session.rollback()
    
    return redirect(url_for('vehicles'))

@app.route('/api/brands')
def get_brands():
    """Get all car brands."""
    brands = CarBrand.query.order_by(CarBrand.name).all()
    return {'brands': [{'id': b.id, 'name': b.name} for b in brands]}

@app.route('/api/models/<int:brand_id>')
def get_models(brand_id):
    """Get models for a specific brand."""
    models = CarModel.query.filter_by(brand_id=brand_id).order_by(CarModel.name).all()
    return {'models': [{'id': m.id, 'name': m.name} for m in models]}

@app.route('/api/years')
def get_years():
    """Get available years for vehicles."""
    from datetime import datetime
    current_year = datetime.now().year
    years = list(range(current_year + 1, 1970, -1))  # Next year to 1970
    return {'years': years}

@app.route('/quotations')
def quotations():
    """List all saved quotations."""
    quotations_list = Quotation.query.order_by(Quotation.created_at.desc()).all()
    return render_template('quotations.html', quotations=quotations_list)

@app.route('/quotations/<int:quotation_id>')
def view_quotation(quotation_id):
    """View a specific quotation."""
    quotation = Quotation.query.get_or_404(quotation_id)
    return render_template('view_quotation.html', quotation=quotation)

@app.route('/quotations/delete/<int:quotation_id>', methods=['POST'])
def delete_quotation(quotation_id):
    """Delete a quotation."""
    try:
        quotation = Quotation.query.get_or_404(quotation_id)
        db.session.delete(quotation)
        db.session.commit()
        flash('Orçamento excluído com sucesso!', 'success')
    except Exception as e:
        logging.error(f"Error deleting quotation: {e}")
        flash('Erro ao excluir orçamento.', 'error')
        db.session.rollback()
    
    return redirect(url_for('quotations'))

@app.errorhandler(413)
def too_large(e):
    """Handle file too large error."""
    flash('Arquivo muito grande. O tamanho máximo permitido é 16MB.', 'error')
    return redirect(url_for('index'))

@app.errorhandler(Exception)
def handle_exception(e):
    """Handle general exceptions."""
    logging.error(f"Unhandled exception: {e}")
    flash('Ocorreu um erro interno. Tente novamente.', 'error')
    return redirect(url_for('index'))
