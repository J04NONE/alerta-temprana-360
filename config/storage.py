from whitenoise.storage import CompressedManifestStaticFilesStorage


class NonStrictManifestStorage(CompressedManifestStaticFilesStorage):
    manifest_strict = False
