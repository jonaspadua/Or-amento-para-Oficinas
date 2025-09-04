from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
from sqlalchemy import func

db = SQLAlchemy()

class WorkshopConfig(db.Model):
    """Configuration table for workshop information."""
    __tablename__ = 'workshop_config'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(255), nullable=False)
    cnpj = db.Column(db.String(20), nullable=False)
    phone = db.Column(db.String(20), nullable=False)
    address = db.Column(db.Text, nullable=False)
    logo_filename = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def to_dict(self):
        """Convert to dictionary for easy use in templates."""
        return {
            'id': self.id,
            'name': self.name,
            'cnpj': self.cnpj,
            'phone': self.phone,
            'address': self.address,
            'logo_filename': self.logo_filename
        }

class CarBrand(db.Model):
    """Car brands catalog."""
    __tablename__ = 'car_brands'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False, unique=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationship with models
    models = db.relationship('CarModel', backref='brand', lazy=True, cascade='all, delete-orphan')

class CarModel(db.Model):
    """Car models catalog."""
    __tablename__ = 'car_models'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    brand_id = db.Column(db.Integer, db.ForeignKey('car_brands.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    __table_args__ = (db.UniqueConstraint('name', 'brand_id'),)

class Vehicle(db.Model):
    """Vehicle information table."""
    __tablename__ = 'vehicles'
    
    id = db.Column(db.Integer, primary_key=True)
    brand = db.Column(db.String(100), nullable=False)
    model = db.Column(db.String(100), nullable=False)
    year = db.Column(db.Integer, nullable=False)
    license_plate = db.Column(db.String(10), nullable=False, unique=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        """Convert to dictionary for easy use in templates."""
        return {
            'id': self.id,
            'brand': self.brand,
            'model': self.model,
            'year': self.year,
            'license_plate': self.license_plate
        }
    
    def display_name(self):
        """Display name for dropdown."""
        return f"{self.brand} {self.model} ({self.year}) - {self.license_plate}"

class ServiceItem(db.Model):
    """Service items with pricing breakdown."""
    __tablename__ = 'service_items'
    
    id = db.Column(db.Integer, primary_key=True)
    quotation_id = db.Column(db.Integer, db.ForeignKey('quotations.id'), nullable=False)
    description = db.Column(db.Text, nullable=False)
    service_price = db.Column(db.Numeric(10, 2), default=0.00)
    parts_price = db.Column(db.Numeric(10, 2), default=0.00)
    labor_price = db.Column(db.Numeric(10, 2), default=0.00)
    
    @property
    def total_price(self):
        return float(self.service_price or 0) + float(self.parts_price or 0) + float(self.labor_price or 0)

class Quotation(db.Model):
    """Stored quotations for future reference."""
    __tablename__ = 'quotations'
    
    id = db.Column(db.Integer, primary_key=True)
    # Workshop data (can be historical)
    workshop_name = db.Column(db.String(255), nullable=False)
    workshop_cnpj = db.Column(db.String(20), nullable=False)
    workshop_phone = db.Column(db.String(20), nullable=False)
    workshop_address = db.Column(db.Text, nullable=False)
    
    # Client data
    client_name = db.Column(db.String(255), nullable=False)
    client_phone = db.Column(db.String(20), nullable=False)
    quote_date = db.Column(db.Date, nullable=False)
    
    # Vehicle data
    car_brand = db.Column(db.String(100), nullable=False)
    car_model = db.Column(db.String(100), nullable=False)
    car_year = db.Column(db.Integer, nullable=False)
    license_plate = db.Column(db.String(10), nullable=False)
    
    # Totals
    total_service = db.Column(db.Numeric(10, 2), default=0.00)
    total_parts = db.Column(db.Numeric(10, 2), default=0.00)
    total_labor = db.Column(db.Numeric(10, 2), default=0.00)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    service_items = db.relationship('ServiceItem', backref='quotation', lazy=True, cascade='all, delete-orphan')
    
    @property
    def total_amount(self):
        return float(self.total_service or 0) + float(self.total_parts or 0) + float(self.total_labor or 0)
    
    @property
    def quotation_number(self):
        return f"ORC-{self.id:06d}"