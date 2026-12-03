"""fieldkit.workshop: the integration workshop's added methods (Definitive Edition, Chapter 19 / original 31).

contract    a versioned output contract in the JSON Schema 2020-12 vocabulary, a dependency-free validator,
            a consumer-aware compatibility check and the Semantic Versioning bump it requires
replay      the C11 replay: strict contract with one bounded repair against a lenient parser
trajectory  a path spec, rules T1 to T8, the outcome-versus-path two-by-two, pass^k and pass@k
desk        the intake desk's human review plan, built on fieldkit.review (Chapter 18)
world       the labeled synthetic replay parameters (case WS-1931, seed 19)

Book layer: the package version stays 0.1.0. Everything numeric here is a labeled synthetic stand-in.
"""
from . import world, contract, replay, trajectory, desk  # noqa: F401

WORKSHOP_VERSION = "1.0"
