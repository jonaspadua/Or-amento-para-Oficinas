# Sistema de Orçamento - Oficina Mecânica

## Overview

This is a Flask-based web application for generating PDF quotations for automotive workshop services. The system provides a user-friendly form interface where workshop owners can input their business information, client details, and service specifications to automatically generate professional PDF quotations. The application uses ReportLab for PDF generation and Bootstrap for responsive frontend design.

## User Preferences

Preferred communication style: Simple, everyday language.

## System Architecture

### Frontend Architecture
- **Template Engine**: Jinja2 templates with Flask
- **UI Framework**: Bootstrap with dark theme variant for responsive design
- **Styling**: Custom CSS with Font Awesome icons for enhanced visual appeal
- **Form Handling**: HTML5 forms with client-side validation and Flask server-side processing
- **Navigation**: Multi-page application with navbar navigation between sections

### Backend Architecture
- **Web Framework**: Flask with PostgreSQL database integration
- **Database**: SQLAlchemy ORM with PostgreSQL backend for data persistence
- **PDF Generation**: ReportLab library for creating professional quotation documents
- **File Handling**: Werkzeug utilities for secure file uploads with extension validation
- **Session Management**: Flask sessions with configurable secret key
- **Error Handling**: Flash messages for user feedback and logging for debugging

### Database Schema
- **WorkshopConfig**: Stores workshop information (name, CNPJ, phone, address, logo)
- **Vehicle**: Stores vehicle information (brand, model, year, license plate)
- **Relationships**: One-to-many relationship between workshop and vehicles

### Data Flow
- **Configuration Management**: Workshop settings stored in database for reuse
- **Vehicle Management**: Vehicle database with CRUD operations
- **Input Processing**: Form data collection with dropdown selection for existing vehicles
- **File Upload**: Logo upload functionality with size and type restrictions (16MB max, image formats only)
- **PDF Generation**: Dynamic PDF creation with saved configuration data
- **Output Delivery**: Temporary file generation for immediate download

### Security Considerations
- **File Validation**: Restricted file extensions and secure filename handling
- **Upload Limits**: Maximum file size constraints to prevent abuse
- **Session Security**: Environment-based secret key configuration
- **Input Sanitization**: Werkzeug secure filename processing

## External Dependencies

### Core Libraries
- **Flask**: Web application framework for routing and request handling
- **ReportLab**: PDF generation library for creating formatted quotation documents
- **Werkzeug**: WSGI utilities for secure file handling and filename processing

### Frontend Dependencies
- **Bootstrap**: CSS framework loaded via CDN for responsive design
- **Font Awesome**: Icon library via CDN for enhanced UI elements

### Development Tools
- **Python Logging**: Built-in logging module for application debugging
- **Tempfile**: Standard library for secure temporary file creation
- **UUID**: Standard library for unique identifier generation

### Infrastructure Requirements
- **File System**: Local storage for uploaded logos and temporary PDF files
- **Environment Variables**: Configuration support for production deployment secrets