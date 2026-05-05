from fastapi import FastAPI, Request, Depends, Form, HTTPException
from typing import Optional
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from datetime import datetime, date
import models
from database import engine, SessionLocal
from sqlalchemy.exc import IntegrityError
from fastapi.responses import JSONResponse

# Crear tablas automáticamente en la base de datos
models.Base.metadata.create_all(bind=engine)

app = FastAPI()

# Configuración de carpetas de plantillas
templates = Jinja2Templates(directory="templates")

# Dependencia para la sesión de base de datos
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# --- 1. PÁGINA PRINCIPAL ---

@app.get("/", response_class=HTMLResponse)
async def welcome(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="welcome.html",
        context={"request": request}
    )

# --- 2. MÓDULO DE GESTIÓN DE DOMINIOS ---

@app.get("/dominios", response_class=HTMLResponse)
async def gestion_dominios(request: Request, db: Session = Depends(get_db)):
    dominios = db.query(models.Dominio).all()
    hoy = datetime.now().date()
    
    for d in dominios:
        try:
            fecha_venc = datetime.strptime(d.fecha_vencimiento, "%Y-%m-%d").date()
            d.dias_restantes = (fecha_venc - hoy).days
        except (ValueError, TypeError):
            d.dias_restantes = 0

    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={"request": request, "dominios": dominios}
    )

@app.post("/agregar")
async def agregar_dominio(
    nombre: str = Form(...), estado: str = Form(...),
    contacto_admin: str = Form(...), correo: str = Form(...),
    telefono: str = Form(...), fecha_registro: str = Form(...),
    fecha_vencimiento: str = Form(...), db: Session = Depends(get_db)
):
    nuevo = models.Dominio(
        nombre=nombre, estado=estado, contacto_admin=contacto_admin,
        correo=correo, telefono=telefono, fecha_registro=fecha_registro,
        fecha_vencimiento=fecha_vencimiento
    )
    db.add(nuevo)
    db.commit()
    return RedirectResponse(url="/dominios", status_code=303)

@app.get("/eliminar/{dominio_id}")
async def eliminar_dominio(dominio_id: int, db: Session = Depends(get_db)):
    dominio = db.query(models.Dominio).filter(models.Dominio.id == dominio_id).first()
    if dominio:
        db.delete(dominio)
        db.commit()
    return RedirectResponse(url="/dominios", status_code=303)

# --- 3. MÓDULO DE GESTIÓN DE DISPOSITIVOS ---

@app.get("/dispositivos", response_class=HTMLResponse)
async def gestion_dispositivos(request: Request, serie: Optional[str] = None, db: Session = Depends(get_db)):
    query = db.query(models.Dispositivo)
    if serie:
        query = query.filter(models.Dispositivo.serie.ilike(f"%{serie}%"))
    equipos = query.all()
    
    return templates.TemplateResponse(
        request=request,
        name="dispositivos.html",
        context={"request": request, "equipos": equipos, "serie": serie or ""}
    )



@app.post("/agregar-dispositivo")
async def agregar_dispositivo(
    dispositivo_id: str = Form(None), 
    tipo: str = Form(...), 
    marca: str = Form(...), 
    modelo: str = Form(...),
    serie: str = Form(...),
    ultimo_mantenimiento: str = Form(...),
    empresa: str = Form(...),
    sucursal: str = Form(...),
    usuario: str = Form(...),
    estado: str = Form(...),
    comentarios: str = Form(None), # Nuevo campo para texto extenso
    db: Session = Depends(get_db)
):
    try:
        # --- 1. LÓGICA DE ACTUALIZACIÓN (Si el ID existe) ---
        if dispositivo_id and dispositivo_id.strip():
            equipo_existente = db.query(models.Dispositivo).filter(models.Dispositivo.id == int(dispositivo_id)).first()
            
            if equipo_existente:
                # Actualizamos los campos con la información del formulario
                equipo_existente.tipo = tipo
                equipo_existente.marca = marca
                equipo_existente.modelo = modelo
                equipo_existente.serie = serie
                equipo_existente.ultimo_mantenimiento = ultimo_mantenimiento
                equipo_existente.empresa = empresa
                equipo_existente.sucursal = sucursal
                equipo_existente.usuario_asignado = usuario
                equipo_existente.estado_tecnico = estado
                equipo_existente.comentarios = comentarios # Guardar comentario extenso
                
                db.commit()
                return JSONResponse(
                    status_code=200, 
                    content={"status": "success", "message": "Dispositivo actualizado correctamente"}
                )

        # --- 2. LÓGICA DE CREACIÓN (Si no hay ID) ---
        # Validamos duplicados de serie antes de insertar
        existe_serie = db.query(models.Dispositivo).filter(models.Dispositivo.serie == serie).first()
        if existe_serie:
            return JSONResponse(
                status_code=400, 
                content={"status": "error", "message": f"El número de serie '{serie}' ya está registrado."}
            )

        nuevo = models.Dispositivo(
            tipo=tipo, 
            marca=marca, 
            modelo=modelo, 
            serie=serie,
            ultimo_mantenimiento=ultimo_mantenimiento,
            empresa=empresa,
            sucursal=sucursal,
            usuario_asignado=usuario,
            estado_tecnico=estado,
            comentarios=comentarios # Guardar comentario extenso
        )
        
        db.add(nuevo)
        db.commit()
        
        return JSONResponse(
            status_code=200, 
            content={"status": "success", "message": "Dispositivo registrado con éxito"}
        )

    except IntegrityError:
        db.rollback()
        return JSONResponse(
            status_code=400, 
            content={"status": "error", "message": "Error: El número de serie ya existe en la base de datos."}
        )
    except Exception as e:
        db.rollback()
        return JSONResponse(
            status_code=500, 
            content={"status": "error", "message": f"Error interno: {str(e)}"}
        )

@app.get("/eliminar-dispositivo/{dispositivo_id}")
async def eliminar_dispositivo(dispositivo_id: int, db: Session = Depends(get_db)):
    equipo = db.query(models.Dispositivo).filter(models.Dispositivo.id == dispositivo_id).first()
    if equipo:
        db.delete(equipo)
        db.commit()
    return RedirectResponse(url="/dispositivos", status_code=303)

# --- 4. OTROS SERVICIOS ---

@app.post("/login")
async def login(password: str = Form(...)):
    if password == "admin123":
        return {"status": "success"}
    raise HTTPException(status_code=401, detail="Contraseña incorrecta")

@app.post("/actualizar-vencimiento/{dominio_id}")
async def actualizar_vencimiento(
    dominio_id: int, 
    nueva_fecha: str = Form(...), 
    db: Session = Depends(get_db)
):
    dominio = db.query(models.Dominio).filter(models.Dominio.id == dominio_id).first()
    if dominio:
        dominio.fecha_vencimiento = nueva_fecha
        db.commit()
    return RedirectResponse(url="/dominios", status_code=303)

@app.get("/agenda", response_class=HTMLResponse)
async def ver_agenda(request: Request, db: Session = Depends(get_db)):
    visitas = db.query(models.AgendaSoporte)\
        .order_by(models.AgendaSoporte.fecha_visita.asc())\
        .all()

    return templates.TemplateResponse(
        request=request,
        name="agenda.html",
        context={
            "request": request,
            "visitas": visitas,
            "hoy": date.today()
        }
    )


@app.post("/agendar-visita")
async def agendar_visita(
    fecha_visita: str = Form(...),
    empresa: str = Form(...),
    sucursal: str = Form(...),
    db: Session = Depends(get_db)
):
    fecha_dt = datetime.strptime(fecha_visita, "%Y-%m-%d").date()

    nueva = models.AgendaSoporte(
        fecha_visita=fecha_dt,
        empresa=empresa,
        sucursal=sucursal
    )

    db.add(nueva)
    db.commit()

    return RedirectResponse(url="/agenda", status_code=303)


@app.get("/eliminar-visita/{visita_id}")
async def eliminar_visita(visita_id: int, db: Session = Depends(get_db)):
    visita = db.query(models.AgendaSoporte)\
        .filter(models.AgendaSoporte.id == visita_id)\
        .first()

    if visita:
        db.delete(visita)
        db.commit()

    return RedirectResponse(url="/agenda", status_code=303)