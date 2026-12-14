"""Compare equal external loads across tissue and receptor histories.

All values are dimensionless experimental inputs and abstract simulation
steps. This experiment composes existing models; it does not add a biological
mechanism or claim physiological calibration.
"""
from nca.receptor_adaptation import (
    AdaptationMode,
    AdaptationParameters,
    AdaptiveMechanoreceptor,
)
from nca.tissue_mechanics import SurfaceTissueMechanics, TissueMechanicalParameters


def make_tissue():
    return SurfaceTissueMechanics(
        TissueMechanicalParameters(sectors=2, response_rate=0.5)
    )


def make_receptor():
    return AdaptiveMechanoreceptor(AdaptationParameters(
        mode=AdaptationMode.SUSTAINED,
        adaptation_rate=0.3,
        adaptation_depth=0.8,
    ))


def main():
    fresh_tissue = make_tissue()
    history_tissue = make_tissue()
    for _ in range(4):
        history_tissue.update((0.8, 0.0))
    for _ in range(2):
        history_tissue.update((0.0, 0.0))

    fresh_frame = fresh_tissue.update((0.6, 0.0))
    history_frame = history_tissue.update((0.6, 0.0))
    fresh_input = fresh_frame.internal_sector_strains[0]
    history_input = history_frame.internal_sector_strains[0]

    fresh_receptor = make_receptor()
    adapted_receptor = make_receptor()
    for _ in range(5):
        adapted_receptor.step(0.6)

    print("same external load, different tissue history")
    print({
        "external_load": 0.6,
        "fresh_internal_state": round(fresh_input, 6),
        "prior_load_internal_state": round(history_input, 6),
        "fresh_receptor_output": round(fresh_receptor.step(fresh_input).signal, 6),
        "history_receptor_output": round(adapted_receptor.step(history_input).signal, 6),
    })

    print("same receptor input, different receptor history")
    fresh = make_receptor()
    adapted = make_receptor()
    for _ in range(5):
        adapted.step(0.6)
    print({
        "receptor_input": 0.6,
        "fresh_output": round(fresh.step(0.6).signal, 6),
        "adapted_output": round(adapted.step(0.6).signal, 6),
    })

    print("same receptor input after different recovery intervals")
    immediate = make_receptor()
    recovered = make_receptor()
    for receptor in (immediate, recovered):
        for _ in range(5):
            receptor.step(0.6)
    immediate.step(0.0)
    for _ in range(5):
        recovered.step(0.0)
    print({
        "repeated_input": 0.6,
        "short_recovery_output": round(immediate.step(0.6).signal, 6),
        "longer_recovery_output": round(recovered.step(0.6).signal, 6),
    })


if __name__ == "__main__":
    main()
