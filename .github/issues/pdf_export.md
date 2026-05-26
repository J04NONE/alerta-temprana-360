Reemplazar el placeholder actual de exportacion por un endpoint backend que genere PDF con membrete institucional.

**Estado actual:** Exportacion muestra mensaje "Pendiente de implementacion en backend".

**Criterios de aceptacion:**
- Endpoint GET /api/v1/estudiantes/{id}/exportar-pdf/
- PDF con membrete institucional, logo, datos del estudiante
- Sin ID completo del estudiante (RB-31)
- Timestamp generado por servidor
