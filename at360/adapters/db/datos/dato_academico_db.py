from at360.domain.dato_academico import DatoAcademico
from .models import DatoAcademicoORM


class DatoAcademicoRepositorioDB:

    def guardar_lote(self, datos: list[DatoAcademico]) -> int:
        orms = [
            DatoAcademicoORM(
                estudiante_id  = d.estudiante_id,
                nombre         = d.nombre,
                asignatura     = d.asignatura,
                nota           = d.nota,
                num_matriculas = d.num_matriculas,
                docente_id     = d.docente_id,
            )
            for d in datos
        ]
        DatoAcademicoORM.objects.bulk_create(orms)
        return len(orms)

    @staticmethod
    def _to_domain(orm: DatoAcademicoORM) -> DatoAcademico:
        return DatoAcademico(
            estudiante_id  = orm.estudiante_id,
            nombre         = orm.nombre,
            asignatura     = orm.asignatura,
            nota           = orm.nota,
            num_matriculas = orm.num_matriculas,
            docente_id     = orm.docente_id,
        )
