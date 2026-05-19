from at360.domain.usuario import Usuario, NivelAcceso


def resolve_domain_user(request_user) -> Usuario | None:
    """
    Convierte request.user (UsuarioORM de Django) a Usuario de dominio puro.
    Llamar al inicio de cada view antes de invocar Use Cases.
    Retorna None si el usuario no está autenticado.
    """
    if not request_user or not request_user.is_authenticated:
        return None
    return Usuario(
        id=request_user.pk,
        correo=request_user.email,
        nombre_completo=request_user.first_name,
        rol=request_user.rol,
        sede_id=request_user.sede_id,
        nivel_acceso=NivelAcceso(request_user.nivel_acceso),
    )
