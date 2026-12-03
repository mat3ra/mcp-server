import os

from .environment import EnvironmentCredentialSource
from .request import RequestHeaderCredentialSource
from .source import CredentialSource

CREDENTIAL_SOURCE_ENV_VAR = "MAT3RA_MCP_CREDENTIAL_SOURCE"
CREDENTIAL_SOURCE_CLASS_BY_NAME = {
    "environment": EnvironmentCredentialSource,
    "request_headers": RequestHeaderCredentialSource,
}


def create_credential_source(name: str) -> CredentialSource:
    """
    Returns the credential source with that name, or raises with the names there are.
    """
    if name not in CREDENTIAL_SOURCE_CLASS_BY_NAME:
        raise ValueError(f"'{name}' is not a credential source. Sources: {sorted(CREDENTIAL_SOURCE_CLASS_BY_NAME)}")
    return CREDENTIAL_SOURCE_CLASS_BY_NAME[name]()


credential_source = create_credential_source(os.environ.get(CREDENTIAL_SOURCE_ENV_VAR, "environment"))
