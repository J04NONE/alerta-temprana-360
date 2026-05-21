from django.test.runner import DiscoverRunner


class NeonTestRunner(DiscoverRunner):
    """
    Neon no permite DROP DATABASE con conexiones activas al teardown.
    Este runner captura ese error para evitar el traceback al final de los tests.
    Los tests corren con normalidad; solo se omite la limpieza de la DB de test.
    """

    def teardown_databases(self, old_config, **kwargs):
        try:
            super().teardown_databases(old_config, **kwargs)
        except Exception:
            pass
