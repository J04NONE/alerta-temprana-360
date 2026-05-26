#!/usr/bin/env python3
"""
Generador de dataset demo completo para Alerta Temprana 360.
Crea 120 estudiantes, 10 docentes, 3 rectores, 2 coordinadores, 1 admin, 6 padres.

Uso:
    python scripts/generar_demo_completo.py              → escribe demo_completo.csv
    python scripts/generar_demo_completo.py --seed-db     → escribe CSV + siembra directo en BD
"""

import csv, os, sys, random, argparse
from datetime import datetime, timezone, timedelta

random.seed(42)

PWD = 'Demo1234!'
AHORA = datetime.now(tz=timezone.utc)
SEDES = [1, 2, 3]

# ─── CONFIGURACIÓN ───────────────────────────────────────────────────────────

N_DOCENTES = 10
N_COORDINADORES = 2
N_RECTORES = 3
N_ESTUDIANTES = 120
N_PADRES = 6

ASIGNATURAS = [
    'Matematicas', 'Espanol', 'Ciencias Naturales', 'Sociales',
    'Ingles', 'Educacion Fisica', 'Artes', 'Filosofia',
    'Fisica', 'Quimica', 'Biologia', 'Estadistica',
    'Etica y Valores', 'Tecnologia', 'Musica',
]

TIPOS_ALERTA = [
    ('MOD-01', 'critico', 'Abuso y Violencia'),
    ('MOD-02', 'alto', 'Accidentalidad Escolar'),
    ('MOD-03', 'critico', 'Conducta Suicida'),
    ('MOD-04', 'alto', 'Consumo de SPA'),
    ('MOD-05', 'medio', 'Maternidad/Paternidad Tempranas'),
    ('MOD-06', 'medio', 'Trastornos de Aprendizaje'),
]

TIPOS_INTERVENCION = [
    'Llamada telefonica', 'Remision a orientacion',
    'Contacto a acudiente', 'Acompanamiento pedagogico',
    'Citacion a padres', 'Entrevista personal',
    'Remision a salud mental', 'Seguimiento academico',
]

OBSERVACIONES = [
    'Se contacto al acudiente para informar sobre la situacion.',
    'Se remite el caso a orientacion escolar para valoracion.',
    'Se programa acompanamiento pedagogico semanal.',
    'Se cita a los padres para reunion presencial.',
    'Se realiza entrevista con el estudiante y se firma compromiso.',
    'Se informa a coordinacion para seguimiento del caso.',
    'Se deriva a salud mental para atencion especializada.',
    'Se establece plan de mejoramiento academico con el estudiante.',
]

NOMBRES_FEM = [
    'Sofia', 'Valentina', 'Maria', 'Gabriela', 'Camila', 'Isabella',
    'Valeria', 'Luciana', 'Salome', 'Daniela', 'Andrea', 'Natalia',
    'Laura', 'Paula', 'Ana', 'Mariana', 'Carolina', 'Juliana',
    'Catalina', 'Ximena', 'Alejandra', 'Manuela', 'Diana', 'Tatiana',
    'Veronica', 'Lorena', 'Patricia', 'Martha', 'Claudia', 'Rocio',
    'Liliana', 'Margarita', 'Carmen', 'Teresa', 'Rosa', 'Gloria',
    'Esperanza', 'Luz', 'Stella', 'Amanda', 'Cristina', 'Monica',
    'Elena', 'Ruth', 'Sandra', 'Leticia', 'Beatriz', 'Adriana',
    'Susana', 'Dora', 'Graciela', 'Consuelo', 'Ruby', 'Sara',
    'Daniela', 'Luisa', 'Johana', 'Angela', 'Yolanda', 'Nancy',
]

NOMBRES_MASC = [
    'Carlos', 'Juan', 'Luis', 'Diego', 'Andres', 'Santiago',
    'Felipe', 'Miguel', 'Sebastian', 'Alejandro', 'David', 'Jorge',
    'Manuel', 'Cristian', 'Javier', 'Ricardo', 'Fernando', 'Pablo',
    'Oscar', 'Ivan', 'Victor', 'Mauricio', 'Hector', 'Raul',
    'Jose', 'Pedro', 'Ramon', 'Julio', 'Alberto', 'Hernan',
    'Guillermo', 'Francisco', 'Gustavo', 'Eduardo', 'Alvaro', 'Arturo',
    'Rafael', 'Jaime', 'Mario', 'Enrique', 'Carlos', 'Martin',
    'Leonardo', 'Agustin', 'Nelson', 'Cesar', 'Antonio', 'Joaquin',
    'Tomas', 'Emilio', 'Rodrigo', 'Gabriel', 'Daniel', 'Wilmer',
    'Esteban', 'Milton', 'Lorenzo', 'Dario', 'Marco', 'Federico',
]

APELLIDOS = [
    'Garcia', 'Rodriguez', 'Martinez', 'Lopez', 'Gonzalez',
    'Perez', 'Sanchez', 'Ramirez', 'Cruz', 'Flores',
    'Gomez', 'Morales', 'Ortiz', 'Reyes', 'Vargas',
    'Castro', 'Romero', 'Moreno', 'Alvarez', 'Torres',
    'Herrera', 'Medina', 'Castillo', 'Rojas', 'Diaz',
    'Silva', 'Vega', 'Campos', 'Peña', 'Mendoza',
    'Delgado', 'Aguilar', 'Cabrera', 'Rivera', 'Navarro',
    'Acosta', 'Fuentes', 'Salazar', 'Guerrero', 'Paredes',
    'Chavez', 'Nieto', 'Cardenas', 'Leon', 'Molina',
    'Vera', 'Espinoza', 'Santos', 'Iglesias', 'Pascual',
]

DESCRIPCIONES_ALERTA = [
    "Estudiante presenta conducta suicida segun reporte de orientacion.",
    "Presunto caso de abuso fisico reportado por el estudiante.",
    "Estudiante sufrio caida en patio de recreo con lesiones leves.",
    "Consumo de sustancias psicoactivas detectado en instalaciones.",
    "Embarazo adolescente confirmado por centro de salud.",
    "Bajo rendimiento academico reiterado en varias asignaturas.",
    "Estudiante presenta autolesiones detectadas por companero.",
    "Accidente deportivo durante clase de educacion fisica.",
    "Estudiante reporta acoso escolar por parte de companeros.",
    "Inasistencia reiterada sin justificacion por mas de 15 dias.",
    "Estudiante en situacion de riesgo por violencia intrafamiliar.",
    "Trastorno alimenticio detectado por el docente de aula.",
]

# ─── GENERACIÓN DE DATOS ────────────────────────────────────────────────────

def generar_usuarios():
    rows = []
    masc = list(NOMBRES_MASC)
    fem = list(NOMBRES_FEM)

    def pop_name(pool):
        n = random.choice(pool)
        pool.remove(n)
        return n

    rows.append(('AdminTI', 'admin@colegio.edu', PWD, 'Admin', 'Sistema', 1))

    for i in range(N_RECTORES):
        n = pop_name(masc)
        a = random.choice(APELLIDOS)
        rows.append(('Rector', f'rector{i+1}@colegio.edu', PWD, n, a, SEDES[i % len(SEDES)]))

    for i in range(N_COORDINADORES):
        n = pop_name(masc)
        a = random.choice(APELLIDOS)
        rows.append(('Coordinador', f'coordinador{i+1}@colegio.edu', PWD, n, a, SEDES[i % len(SEDES)]))

    for i in range(N_DOCENTES):
        pool = fem if random.choice([True, False]) else masc
        n = pop_name(pool)
        a = random.choice(APELLIDOS)
        sede = SEDES[i % len(SEDES)]
        rows.append(('Docente', f'docente{i+1}@colegio.edu', PWD, n, a, sede))

    return rows

def generar_estudiantes():
    rows = []
    masc = list(NOMBRES_MASC)
    fem = list(NOMBRES_FEM)
    apellidos = list(APELLIDOS)

    for i in range(1, N_ESTUDIANTES + 1):
        pool = fem if random.choice([True, False]) else masc
        if not pool:
            pool = masc if len(masc) > 0 else fem
            if not pool:
                pool = list(NOMBRES_MASC + NOMBRES_FEM)
        n = random.choice(pool)
        a = random.choice(apellidos)
        email = f'est{i:03d}@colegio.edu'
        sede = SEDES[(i - 1) % len(SEDES)]
        rows.append(('Estudiante', email, PWD, n, a, sede))
    return rows

def generar_academicos(docentes_emails, estudiantes_emails):
    rows = []
    for est_email in estudiantes_emails:
        doc_email = random.choice(docentes_emails)
        n_materias = random.randint(3, 5)
        materias = random.sample(ASIGNATURAS, n_materias)
        for materia in materias:
            # 20% chance of risk indicator
            if random.random() < 0.08:
                nota = 0.0
                nmat = random.randint(1, 2)
            elif random.random() < 0.05:
                nota = random.uniform(1.0, 2.5)
                nmat = random.randint(3, 5)
            else:
                nota = round(random.uniform(1.0, 5.0), 1)
                nmat = random.randint(1, 2)
            rows.append((est_email, doc_email, materia, f'{nota:.1f}', str(nmat)))
    return rows

def generar_alertas(estudiantes_emails, docentes_emails):
    rows = []
    # Seleccionar ~15 estudiantes para alertas manuales
    candidatos = random.sample(estudiantes_emails, min(18, len(estudiantes_emails)))
    for est in candidatos:
        doc = random.choice(docentes_emails)
        modulo, nivel, _ = random.choice(TIPOS_ALERTA)
        desc = random.choice(DESCRIPCIONES_ALERTA)
        estado = random.choice(['activa', 'activa', 'activa', 'en_seguimiento', 'en_seguimiento', 'cerrada'])
        fecha_inc = (AHORA - timedelta(hours=random.randint(1, 168))).isoformat()
        estado_nna = random.choice(['estable', 'alterado', 'riesgo_inminente'])
        rows.append((est, doc, modulo, nivel, estado, desc, fecha_inc, estado_nna, 'Completa', fecha_inc[:10], estado_nna))
    return rows

def generar_seguimientos(alertas_info):
    rows = []
    for (est_email, doc_email, modulo, nivel, estado, desc, _, _, _, _, _) in alertas_info[:10]:
        if estado != 'cerrada':
            tipo = random.choice(TIPOS_INTERVENCION)
            obs = random.choice(OBSERVACIONES)
            rows.append((doc_email, est_email, modulo, tipo, obs))
    return rows

def generar_vinculos(estudiantes_emails):
    rows = []
    padres_emails = [f'padre{i}@mail.com' for i in range(1, N_PADRES + 1)]
    seleccionados = random.sample(estudiantes_emails, N_PADRES)
    for i, est in enumerate(seleccionados):
        rows.append((padres_emails[i], est))
    return rows

def generar_padres():
    rows = []
    for i in range(1, N_PADRES + 1):
        rows.append(('Padre', f'padre{i}@mail.com', PWD, f'Padre', f'Familia {i}', 1))
    return rows

# ─── ESCRITURA CSV ──────────────────────────────────────────────────────────

SECCION_USUARIOS = 'USUARIOS'
SECCION_PADRES = 'PADRES'
SECCION_ESTUDIANTES = 'ESTUDIANTES'
SECCION_ACADEMICOS = 'ACADEMICOS'
SECCION_ALERTAS = 'ALERTAS'
SECCION_SEGUIMIENTOS = 'SEGUIMIENTOS'
SECCION_VINCULOS = 'VINCULOS'

HEADERS = {
    SECCION_USUARIOS: ['rol', 'email', 'password', 'nombre', 'apellido', 'sede_id'],
    SECCION_PADRES: ['rol', 'email', 'password', 'nombre', 'apellido', 'sede_id'],
    SECCION_ESTUDIANTES: ['rol', 'email', 'password', 'nombre', 'apellido', 'sede_id'],
    SECCION_ACADEMICOS: ['email_estudiante', 'email_docente', 'asignatura', 'nota', 'num_matriculas'],
    SECCION_ALERTAS: ['email_estudiante', 'email_docente', 'modulo', 'nivel_riesgo', 'estado', 'descripcion', 'fecha_incidente', 'estado_nna', 'checklist_descripcion', 'checklist_fecha', 'checklist_estado_nna'],
    SECCION_SEGUIMIENTOS: ['email_actor', 'email_estudiante', 'modulo', 'tipo_intervencion', 'observaciones'],
    SECCION_VINCULOS: ['email_padre', 'email_estudiante'],
}


def escribir_csv(filepath):
    usuarios = generar_usuarios()
    padres = generar_padres()
    todos_usuarios = usuarios + padres
    estudiantes = generar_estudiantes()
    todos_usuarios += estudiantes

    docentes_emails = [u[1] for u in usuarios if u[0] == 'Docente']
    estudiantes_emails = [u[1] for u in estudiantes]

    academicos = generar_academicos(docentes_emails, estudiantes_emails)
    alertas = generar_alertas(estudiantes_emails, docentes_emails)
    seguimientos = generar_seguimientos(alertas)
    vinculos = generar_vinculos(estudiantes_emails)

    with open(filepath, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['### SECCION', SECCION_USUARIOS])
        writer.writerow(HEADERS[SECCION_USUARIOS])
        for u in usuarios:
            writer.writerow(u)
        writer.writerow([])

        writer.writerow(['### SECCION', SECCION_PADRES])
        writer.writerow(HEADERS[SECCION_PADRES])
        for p in padres:
            writer.writerow(p)
        writer.writerow([])

        writer.writerow(['### SECCION', SECCION_ESTUDIANTES])
        writer.writerow(HEADERS[SECCION_ESTUDIANTES])
        for e in estudiantes:
            writer.writerow(e)
        writer.writerow([])

        writer.writerow(['### SECCION', SECCION_ACADEMICOS])
        writer.writerow(HEADERS[SECCION_ACADEMICOS])
        for a in academicos:
            writer.writerow(a)
        writer.writerow([])

        writer.writerow(['### SECCION', SECCION_ALERTAS])
        writer.writerow(HEADERS[SECCION_ALERTAS])
        for a in alertas:
            writer.writerow(a)
        writer.writerow([])

        writer.writerow(['### SECCION', SECCION_SEGUIMIENTOS])
        writer.writerow(HEADERS[SECCION_SEGUIMIENTOS])
        for s in seguimientos:
            writer.writerow(s)
        writer.writerow([])

        writer.writerow(['### SECCION', SECCION_VINCULOS])
        writer.writerow(HEADERS[SECCION_VINCULOS])
        for v in vinculos:
            writer.writerow(v)

    print(f'CSV generado: {filepath}')
    print(f'  Usuarios (sin estudiantes): {len(usuarios)}')
    print(f'  Estudiantes: {len(estudiantes)}')
    print(f'  Padres: {len(padres)}')
    print(f'  Academicos: {len(academicos)}')
    print(f'  Alertas manuales: {len(alertas)}')
    print(f'  Seguimientos: {len(seguimientos)}')
    print(f'  Vinculos: {len(vinculos)}')

    return todos_usuarios, academicos, alertas, seguimientos, vinculos


# ─── SIEMBRA DIRECTA EN BD ──────────────────────────────────────────────────

def seed_db(usuarios_rows, academicos_rows, alertas_rows, seguimientos_rows, vinculos_rows):
    import django
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
    django.setup()

    from django.db import transaction
    from at360.adapters.db.usuarios.models import UsuarioORM, LogAuditoriaORM
    from at360.adapters.db.alertas.models import AlertaORM
    from at360.adapters.db.grupos.models import GrupoAsignacionORM
    from at360.adapters.db.datos.models import DatoAcademicoORM, ImportacionLogORM
    from at360.adapters.db.vinculos.models import VinculoPadreEstudianteORM
    from at360.adapters.db.seguimientos.models import SeguimientoORM

    with transaction.atomic():
        # Limpiar datos existentes
        SeguimientoORM.objects.all().delete()
        AlertaORM.objects.all().delete()
        GrupoAsignacionORM.objects.all().delete()
        DatoAcademicoORM.objects.all().delete()
        VinculoPadreEstudianteORM.objects.all().delete()
        ImportacionLogORM.objects.all().delete()
        LogAuditoriaORM.objects.all().delete()
        UsuarioORM.objects.all().delete()

        email_to_id = {}

        # Crear usuarios (rol, email, password, nombre, apellido, sede_id)
        for u in usuarios_rows:
            rol, email, password, nombre, apellido, sede_id = u
            user = UsuarioORM.objects.create_user(
                username=email, email=email,
                password=password, rol=rol,
                nivel_acceso={
                    'AdminTI': 5, 'Rector': 4, 'Coordinador': 3,
                    'Docente': 2, 'Estudiante': 1, 'Padre': 1,
                }.get(rol, 1),
                sede_id=int(sede_id),
                first_name=nombre, last_name=apellido,
            )
            email_to_id[email] = user.pk

        print(f'  Usuarios creados: {UsuarioORM.objects.count()}')

        # Crear academicos y asignaciones grupo
        grupos_creados = set()
        alertas_generadas = 0

        for a in academicos_rows:
            est_email, doc_email, asignatura, nota, nmat = a
            DatoAcademicoORM.objects.create(
                estudiante_id=email_to_id[est_email],
                nombre=est_email.split('@')[0],
                asignatura=asignatura,
                nota=float(nota),
                num_matriculas=int(nmat),
                docente_id=email_to_id[doc_email],
            )
            # Asignacion grupo
            key = (email_to_id[doc_email], email_to_id[est_email])
            if key not in grupos_creados:
                grupos_creados.add(key)
                GrupoAsignacionORM.objects.get_or_create(
                    docente_id=email_to_id[doc_email],
                    estudiante_id=email_to_id[est_email],
                    defaults={
                        'nombre_estudiante': est_email.split('@')[0],
                        'confirmado_en': AHORA,
                        'vigente_hasta': AHORA + timedelta(days=15),
                        'activo': True,
                        'novedad_pendiente': False,
                    }
                )
            # Alertas MOD-06 automaticas
            if float(nota) == 0.0 or int(nmat) >= 3:
                if not AlertaORM.objects.filter(
                    estudiante_id=email_to_id[est_email],
                    modulo='MOD-06',
                ).exists():
                    AlertaORM.objects.create(
                        modulo='MOD-06', estado='activa', nivel_riesgo='medio',
                        descripcion=f'Indicador indirecto detectado — {asignatura} | nota={nota} | matriculas={nmat}',
                        estudiante_id=email_to_id[est_email],
                        docente_id=email_to_id[doc_email],
                    )
                    alertas_generadas += 1

        print(f'  Academicos creados: {DatoAcademicoORM.objects.count()}')
        print(f'  Asignaciones grupo: {len(grupos_creados)}')
        print(f'  Alertas MOD-06 generadas: {alertas_generadas}')

        # Crear alertas manuales
        for a in alertas_rows:
            est_email, doc_email, modulo, nivel, estado, desc, fecha_inc, estado_nna, ck_desc, ck_fecha, ck_estado = a
            AlertaORM.objects.create(
                modulo=modulo, estado=estado, nivel_riesgo=nivel,
                descripcion=desc,
                estudiante_id=email_to_id[est_email],
                docente_id=email_to_id[doc_email],
                fecha_incidente=datetime.fromisoformat(fecha_inc) if fecha_inc else None,
                estado_nna=estado_nna,
                registro_acciones='Acciones registradas segun protocolo.',
                testigos_evidencias='Docente y orientacion escolar.',
                checklist_sed={
                    'descripcion': ck_desc,
                    'fecha_incidente': ck_fecha,
                    'estado_nna': ck_estado,
                } if ck_desc else None,
            )

        alertas_count = AlertaORM.objects.count()
        # Log auditoria para algunas alertas
        alertas_activas = list(AlertaORM.objects.filter(estado='activa').order_by('?')[:5])
        for al in alertas_activas:
            LogAuditoriaORM.objects.create(
                actor_correo='sistema@at360.interno',
                evento='ALERTA_ESCALADA',
                detalle={'alerta_id': al.pk, 'estudiante_id': al.estudiante_id, 'nivel_riesgo': al.nivel_riesgo},
                timestamp=AHORA - timedelta(hours=random.randint(1, 48)),
            )

        print(f'  Alertas totales: {alertas_count}')
        print(f'  Escalamientos generados: {len(alertas_activas)}')

        # Crear seguimientos
        for s in seguimientos_rows:
            act_email, est_email, modulo, tipo, obs = s
            alerta = AlertaORM.objects.filter(
                estudiante_id=email_to_id[est_email],
                modulo=modulo,
            ).first()
            if alerta:
                SeguimientoORM.objects.create(
                    alerta_id=alerta.pk,
                    actor_id=email_to_id[act_email],
                    tipo_intervencion=tipo,
                    observaciones=obs,
                )

        print(f'  Seguimientos creados: {SeguimientoORM.objects.count()}')

        # Crear vinculos
        for v in vinculos_rows:
            p_email, est_email = v
            if p_email in email_to_id and est_email in email_to_id:
                VinculoPadreEstudianteORM.objects.create(
                    padre_id=email_to_id[p_email],
                    estudiante_id=email_to_id[est_email],
                    vinculado_en=AHORA - timedelta(days=random.randint(5, 60)),
                    activo=True,
                )

        print(f'  Vinculos padre creados: {VinculoPadreEstudianteORM.objects.count()}')

        # Log de importacion
        ImportacionLogORM.objects.create(
            tipo='carga_masiva', archivo='demo_completo_generado.csv',
            actor_id=email_to_id.get('admin@colegio.edu', 1),
            resultado={
                'registros': len(academicos_rows),
                'alertas_generadas': alertas_count,
                'estudiantes': N_ESTUDIANTES,
                'exito': True,
            },
            estado='exitoso',
        )

        print(f'\n✅ Demo cargado exitosamente!')
        print(f'   Todos los usuarios tienen password: {PWD}')
        print(f'   HUB: admin@colegio.edu / {PWD}')


# ─── MAIN ────────────────────────────────────────────────────────────────────

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Generar dataset demo AT360')
    parser.add_argument('--output', default='demo_completo.csv', help='Archivo CSV de salida')
    parser.add_argument('--seed-db', action='store_true', help='Sembrar datos directamente en BD')
    args = parser.parse_args()

    todos_usuarios, academicos, alertas, seguimientos, vinculos = escribir_csv(args.output)

    if args.seed_db:
        print('\nSembrando en base de datos...')
        seed_db(todos_usuarios, academicos, alertas, seguimientos, vinculos)
