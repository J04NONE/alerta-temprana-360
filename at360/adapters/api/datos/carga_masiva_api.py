from collections import defaultdict

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.parsers import MultiPartParser
from rest_framework.permissions import IsAuthenticated

from at360.adapters.api.auth.resolvers import resolve_domain_user
from at360.domain.usuario import NivelAcceso
from at360.adapters.db.alertas.alerta_db import AlertaRepositorioDB
from at360.adapters.db.datos.dato_academico_db import DatoAcademicoRepositorioDB
from at360.adapters.db.datos.models import DatoAcademicoORM
from at360.adapters.db.grupos.grupo_db import GrupoRepositorioDB
from at360.adapters.db.grupos.models import GrupoAsignacionORM
from at360.adapters.db.usuarios.models import UsuarioORM
from at360.application.use_cases.cargar_datos_masivos import CargarDatosMasivosUseCase
from at360.adapters.db.datos.importacion_log_db import ImportacionLogRepositorioDB


class EstudiantesImportadosView(APIView):
    """GET /api/v1/datos/estudiantes-importados/
    Retorna todos los estudiantes con sus datos académicos importados vía CSV."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        actor = resolve_domain_user(request.user)
        if actor is None or actor.nivel_acceso < NivelAcceso.ADMIN_TI:
            return Response(
                {'detalle': 'No tienes permiso para consultar datos importados.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        # Agrupar datos académicos por estudiante_id
        datos = DatoAcademicoORM.objects.all().order_by('nombre', 'asignatura')
        grupos = defaultdict(list)
        for d in datos:
            grupos[d.estudiante_id].append(d)

        if not grupos:
            return Response([])

        estudiante_ids = list(grupos.keys())

        # Obtener asignaciones de grupo (docente asignado)
        asignaciones = {
            a.estudiante_id: a
            for a in GrupoAsignacionORM.objects.filter(
                estudiante_id__in=estudiante_ids, activo=True
            )
        }

        # Mapa de docentes
        docente_ids = {a.docente_id for a in asignaciones.values()}
        docentes = {
            u.id: u
            for u in UsuarioORM.objects.filter(id__in=docente_ids)
        }

        result = []
        for eid in estudiante_ids:
            records = grupos[eid]
            materias = [
                {
                    'asignatura': r.asignatura,
                    'nota': r.nota,
                    'num_matriculas': r.num_matriculas,
                }
                for r in records
            ]
            notas = [r.nota for r in records]
            promedio = round(sum(notas) / len(notas), 1) if notas else 0
            tiene_riesgo = any(n == 0.0 for n in notas)
            matriculas_repetidas = any(r.num_matriculas >= 3 for r in records)

            asignacion = asignaciones.get(eid)
            docente_nombre = ''
            if asignacion and asignacion.docente_id in docentes:
                doc = docentes[asignacion.docente_id]
                docente_nombre = f"{doc.first_name or ''} {doc.last_name or ''}".strip() or doc.email

            entry = {
                'estudiante_id': eid,
                'nombre': records[0].nombre,
                'materias': materias,
                'total_materias': len(materias),
                'promedio': promedio,
                'tiene_riesgo': tiene_riesgo,
                'matriculas_repetidas': matriculas_repetidas,
                'docente_id': asignacion.docente_id if asignacion else None,
                'docente_nombre': docente_nombre,
                'ultima_carga': max((r.cargado_en for r in records if r.cargado_en), default=None),
                'ultima_carga_fmt': max((r.cargado_en.isoformat() for r in records if r.cargado_en), default=None),
            }
            result.append(entry)

        result.sort(key=lambda x: x['estudiante_id'])
        return Response(result)


class CargaMasivaView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes     = [MultiPartParser]

    def post(self, request):

        usuario_dominio = resolve_domain_user(request.user)
        if usuario_dominio.nivel_acceso != NivelAcceso.ADMIN_TI:
            return Response(
                {'detalle': 'No tienes permiso para realizar cargas masivas.'},
                status=status.HTTP_403_FORBIDDEN
            )

        archivo = request.FILES.get('archivo')
        if not archivo:
            return Response(
                {'detalle': 'No se encontró ningún archivo. Envía un CSV en el campo "archivo".'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if not archivo.name.endswith('.csv'):
            return Response(
                {'detalle': 'El archivo debe tener formato CSV.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            contenido = archivo.read().decode('utf-8')
        except UnicodeDecodeError:
            return Response(
                {'detalle': 'El archivo debe estar codificado en UTF-8.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        uc = CargarDatosMasivosUseCase(
            alerta_repo = AlertaRepositorioDB(),
            dato_repo   = DatoAcademicoRepositorioDB(),
            grupo_repo  = GrupoRepositorioDB(),
        )
        resultado = uc.ejecutar(contenido, actor_id=request.user.id)

        if not resultado['exito']:
            return Response(
                {
                    'detalle': 'La carga fue rechazada. Ningún registro fue importado.',
                    'errores': resultado['errores'],
                },
                status=status.HTTP_422_UNPROCESSABLE_ENTITY
            )

        ImportacionLogRepositorioDB().guardar(
            tipo='carga_masiva',
            archivo=archivo.name,
            actor_id=request.user.id,
            resultado=resultado,
            estado='exitoso',
        )

        return Response(resultado, status=status.HTTP_201_CREATED)
