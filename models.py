from sqlalchemy import Column, Integer, String, Date, Text
from database import Base
from sqlalchemy import Column, Integer, String, Date  # <-- Agrega 'Date' aquí
from sqlalchemy.ext.declarative import declarative_base

class Dominio(Base):
    __tablename__ = "dominios"

    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String)
    estado = Column(String)
    contacto_admin = Column(String)
    correo = Column(String)
    telefono = Column(String)
    fecha_registro = Column(String)
    fecha_vencimiento = Column(String)

class Dispositivo(Base):
    """Modelo para el inventario técnico (Laptops, Desktops, etc.)"""
    __tablename__ = "dispositivos"

    id = Column(Integer, primary_key=True, index=True)
    tipo = Column(String)    # Laptop, Desktop, Servidor
    marca = Column(String)   # HP, Dell, Lenovo
    modelo = Column(String)
    serie = Column(String, unique=True)
    usuario_asignado = Column(String)
    estado_tecnico = Column(String) # Funcional, Mantenimiento, Dañado
    
    # --- Nuevos campos agregados hoy ---
    ultimo_mantenimiento = Column(Date)
    empresa = Column(String, default="AlfaCorporacion")
    sucursal = Column(String)
    comentarios = Column(Text, nullable=True)



class AgendaSoporte(Base):
    __tablename__ = "agenda_soporte"

    id = Column(Integer, primary_key=True, index=True)
    fecha_visita = Column(Date, nullable=True)   # 👈 importante
    empresa = Column(String(100))
    sucursal = Column(String(100))