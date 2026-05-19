from rest_framework_simplejwt.serializers import TokenObtainPairSerializer


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token['email'] = user.email
        token['nivel_acceso'] = user.nivel_acceso
        token['rol'] = user.rol
        token['sede_id'] = user.sede_id
        token['nombre_completo'] = user.first_name or user.email.split('@')[0]
        return token
