from datetime import datetime

from at360.application.dtos.escalacion_dto import AlertaEscalacionDTO


UMBRALES_HORAS: dict[str, int] = {
    'critico': 24,
    'alto':    48,
    'medio':   72,
}


class EscalarAlertasUseCase:
    """
    Determina qué alertas deben escalarse al Coordinador por inactividad.

    El umbral se mide desde el último seguimiento registrado. Si no hay
    seguimiento, el contador corre desde la creación de la alerta.

    Retorna únicamente las alertas que superaron su umbral.
    """

    def ejecutar(
        self,
        candidatos: list[AlertaEscalacionDTO],
        ahora: datetime,
    ) -> list[AlertaEscalacionDTO]:
        resultado: list[AlertaEscalacionDTO] = []
        for c in candidatos:
            umbral_h = UMBRALES_HORAS.get(c.nivel_riesgo, 72)
            horas_sin_atencion = (ahora - c.referencia_timestamp).total_seconds() / 3600
            if horas_sin_atencion >= umbral_h:
                resultado.append(c)
        return resultado
