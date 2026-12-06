from datetime import datetime,timedelta,timezone
from contextlib import asynccontextmanager
from typing import Annotated
from fastapi import FastAPI,Depends,HTTPException,Query
from fastapi.exceptions import RequestValidationError
from fastapi.exception_handlers import request_validation_exception_handler
from fastapi.responses import JSONResponse
from cysa.contracts import Timed
from app.auth import read_access,admin_access
from app.repository import Repository
from app.users import KeycloakUsers,build_users_router
from cysa_inventory.router import build_router

DESDE_QUERY = Query(
    description='Inicio inclusivo del rango. Usa ISO 8601 con zona horaria (Z o un desfase como -04:00).',
    examples=['2026-12-06T00:00:00-04:00'],
)
HASTA_QUERY = Query(
    description='Fin exclusivo del rango. Debe ser posterior a desde y el rango puede abarcar hasta 31 días.',
    examples=['2026-12-07T00:00:00-04:00'],
)

def count_window(start, end):
    try:
        start, end = Timed.utc(start), Timed.utc(end)
    except ValueError:
        raise HTTPException(422, 'Fechas con zona horaria requeridas') from None
    if start >= end or end - start > timedelta(days=31):
        raise HTTPException(422, 'Rango válido: mayor a 0 y hasta 31 días')
    return start, end


def create_app(repository=None,user_directory=None):
    repo=repository or Repository()
    @asynccontextmanager
    async def lifespan(app):
        repo.ready()
        yield
    app=FastAPI(title='CYSA S1 — solo monitoreo',version='1.1.0',lifespan=lifespan)
    directory=user_directory or KeycloakUsers()
    app.state.identity=directory
    @app.exception_handler(RequestValidationError)
    async def validation(request,error):
        if request.url.path.startswith('/api/usuarios'):
            # No devolver contraseñas ni el cuerpo de alta en errores de validación.
            return JSONResponse(status_code=422,content={'detail':[
                {key:value for key,value in item.items() if key in ('loc','msg','type')}
                for item in error.errors()]})
        return await request_validation_exception_handler(request,error)
    @app.get('/health',include_in_schema=False)
    def health():return {'status':'ok','activacion_planes':False}
    @app.get(
        '/api/conteos',
        tags=['Monitoreo'],
        summary='Consultar conteos por rango de fechas',
        description='Sin hasta se usa la hora actual. Sin desde se consulta la hora anterior al fin del rango.',
        dependencies=[Depends(read_access)],
    )
    def counts(
        desde: Annotated[datetime | None, DESDE_QUERY] = None,
        hasta: Annotated[datetime | None, HASTA_QUERY] = None,
        interseccion: str | None = None, carril: str | None = None, prueba: bool | None = None,
        limit: int = Query(200, ge=1, le=1000), offset: int = Query(0, ge=0),
    ):
        end=hasta or datetime.now(timezone.utc);start=desde or end-timedelta(hours=1)
        start,end=count_window(start,end)
        rows=repo.counts(start,end,interseccion,carril,prueba,limit,offset)
        return {'items':rows,'limit':limit,'offset':offset,'desde':start,'hasta':end}
    @app.get('/api/reportes/conteos', tags=['Reportes'], summary='Generar un reporte de conteos por fechas',
             dependencies=[Depends(read_access)])
    def report_counts(desde: Annotated[datetime, DESDE_QUERY], hasta: Annotated[datetime, HASTA_QUERY],
                      interseccion: str | None = None,
                      prueba: bool | None = None):
        start, end = count_window(desde, hasta)
        rows, intersections = repo.count_report(start, end, interseccion, prueba)
        columns = ('autos', 'motos', 'micros', 'total')
        summary = {name: dict.fromkeys(columns, 0) for name in ('operacion', 'validacion')}
        for row in rows:
            row['total'] = row['autos'] + row['motos'] + row['micros']
            totals = summary['validacion' if row['prueba'] else 'operacion']
            for column in columns:
                totals[column] += row[column]
        return {'desde': start, 'hasta': end, 'intersecciones': intersections, 'resumen': summary, 'items': rows}
    @app.get('/api/estados',tags=['Monitoreo'],summary='Consultar el estado del controlador',
             dependencies=[Depends(read_access)])
    def states():return {'items':repo.states()}
    app.include_router(build_router(repo,read_access,admin_access))
    app.include_router(build_users_router(directory))
    return app
app=create_app()
