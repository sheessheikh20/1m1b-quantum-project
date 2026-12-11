"""
BB84 Quantum Key Distribution (QKD) & Eavesdropper Detector
1M1B Quantum Computing Virtual Internship - Project 14 (Intermediate)
Author: Mohammad Shees
"""

import os
import numpy as np
import matplotlib.pyplot as plt
from qiskit import QuantumCircuit, transpile
from qiskit_aer import AerSimulator
from qiskit_aer.noise import NoiseModel, depolarizing_error

OUTPUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "outputs")
os.makedirs(OUTPUT_DIR, exist_ok=True)


def encode_bb84_qubit(bit: int, basis: int) -> QuantumCircuit:
    """
    Prepare a single-qubit BB84 state.
    basis = 0 -> Z basis (|0>, |1>)
    basis = 1 -> X basis (|+>, |->)
    """
    qc = QuantumCircuit(1, 1, name="BB84_Qubit")
    if bit == 1:
        qc.x(0)
    if basis == 1:
        qc.h(0)
    qc.barrier()
    return qc


def measure_in_basis(qc: QuantumCircuit, basis: int, clbit: int = 0) -> None:
    """Measure qubit 0 in Z (0) or X (1) basis into classical bit `clbit`."""
    if basis == 1:
        qc.h(0)
    qc.measure(0, clbit)


def simulate_bb84(
    n_qubits: int = 128,
    eavesdrop_prob: float = 0.0,
    noise_prob: float = 0.0,
    seed: int = 42,
):
    """
    Simulate the BB84 protocol with optional Eve intercept-resend and channel noise.
    Returns sifted keys, QBER, eavesdropper detection flag, and sample circuits.
    """
    rng = np.random.default_rng(seed)
    alice_bits = rng.integers(0, 2, size=n_qubits)
    alice_bases = rng.integers(0, 2, size=n_qubits)
    bob_bases = rng.integers(0, 2, size=n_qubits)
    eve_intercepts = rng.random(size=n_qubits) < eavesdrop_prob
    eve_bases = rng.integers(0, 2, size=n_qubits)

    noise_model = None
    if noise_prob > 0.0:
        noise_model = NoiseModel()
        err = depolarizing_error(noise_prob, 1)
        noise_model.add_all_qubit_quantum_error(err, ["x", "h", "id"])

    backend = AerSimulator(noise_model=noise_model, seed_simulator=seed)
    bob_results = np.zeros(n_qubits, dtype=int)
    sample_circuit = None
    bob_circuits = []

    if eavesdrop_prob > 0.0:
        eve_circuits = []
        eve_indices = []
        for i in range(n_qubits):
            qc = encode_bb84_qubit(int(alice_bits[i]), int(alice_bases[i]))
            if eve_intercepts[i]:
                eve_qc = qc.copy()
                measure_in_basis(eve_qc, int(eve_bases[i]), 0)
                eve_circuits.append(eve_qc)
                eve_indices.append(i)

        eve_bits = {}
        if eve_circuits:
            t_eves = transpile(eve_circuits, backend)
            eve_res = backend.run(t_eves, shots=1).result()
            for idx, q_idx in enumerate(eve_indices):
                counts = eve_res.get_counts(idx)
                eve_bits[q_idx] = int(max(counts, key=counts.get))

    for i in range(n_qubits):
        qc = encode_bb84_qubit(int(alice_bits[i]), int(alice_bases[i]))
        if eavesdrop_prob > 0.0 and eve_intercepts[i]:
            eve_bit = eve_bits[i]
            qc = QuantumCircuit(1, 1)
            if eve_bit == 1:
                qc.x(0)
            if eve_bases[i] == 1:
                qc.h(0)
            qc.barrier(label="Eve")

        if noise_prob > 0.0:
            qc.id(0)

        measure_in_basis(qc, int(bob_bases[i]), 0)
        if sample_circuit is None and (eavesdrop_prob == 0 or eve_intercepts[i]):
            sample_circuit = qc
        bob_circuits.append(qc)

    t_bobs = transpile(bob_circuits, backend)
    bob_res = backend.run(t_bobs, shots=1).result()
    for i in range(n_qubits):
        counts = bob_res.get_counts(i)
        bob_results[i] = int(max(counts, key=counts.get))

    # Basis sifting: keep bits where Alice and Bob chose the same basis
    matching_mask = alice_bases == bob_bases
    alice_sifted = alice_bits[matching_mask]
    bob_sifted = bob_results[matching_mask]

    errors = int(np.sum(alice_sifted != bob_sifted))
    sifted_len = len(alice_sifted)
    qber = (errors / sifted_len) if sifted_len > 0 else 0.0
    eve_detected = qber > 0.11  # Shor-Preskill 11% QBER security threshold

    return {
        "n_qubits": n_qubits,
        "sifted_length": sifted_len,
        "errors": errors,
        "qber": qber,
        "eve_detected": eve_detected,
        "alice_sifted": alice_sifted,
        "bob_sifted": bob_sifted,
        "sample_circuit": sample_circuit,
    }


def xor_encrypt_decrypt(message: str, key_bits: np.ndarray) -> str:
    """Demonstrate one-time-pad style XOR encryption using the sifted quantum key."""
    msg_bytes = message.encode("utf-8")
    if len(key_bits) < 8:
        return ""
    key_bytes = np.packbits(key_bits[: (len(key_bits) // 8) * 8])
    out = bytes([b ^ key_bytes[i % len(key_bytes)] for i, b in enumerate(msg_bytes)])
    return out.hex()


def save_plots(res_clean, res_eve, res_noisy):
    """Save Qiskit circuit diagrams and QBER/measurement visualizations."""
    if res_clean["sample_circuit"] is not None:
        fig = res_clean["sample_circuit"].draw("mpl")
        fig.savefig(os.path.join(OUTPUT_DIR, "bb84_circuit_no_eve.png"), dpi=180, bbox_inches="tight")
        plt.close(fig)

    if res_eve["sample_circuit"] is not None:
        fig = res_eve["sample_circuit"].draw("mpl")
        fig.savefig(os.path.join(OUTPUT_DIR, "bb84_circuit_with_eve.png"), dpi=180, bbox_inches="tight")
        plt.close(fig)

    # 1. QBER Comparison Plot
    labels = ["Secure Channel\n(No Eve)", "Noisy Channel\n(5% Depolarizing)", "Active Eavesdropper\n(Eve 100%)"]
    qbers = [res_clean["qber"] * 100, res_noisy["qber"] * 100, res_eve["qber"] * 100]
    colors = ["#10b981", "#f59e0b", "#ef4444"]

    fig, ax = plt.subplots(figsize=(8, 4.8))
    bars = ax.bar(labels, qbers, color=colors, width=0.52, edgecolor="#1e293b", linewidth=1)
    ax.axhline(11.0, color="#2563eb", linestyle="--", linewidth=1.6, label="Security Threshold (11% QBER)")
    ax.set_ylabel("Quantum Bit Error Rate (%)")
    ax.set_title("BB84 QKD Eavesdropper Detection: QBER Across Channel Scenarios")
    ax.set_ylim(0, max(35, max(qbers) + 6))
    ax.legend(loc="upper left")
    for bar, val in zip(bars, qbers):
        ax.text(bar.get_x() + bar.get_width() / 2, val + 0.8, f"{val:.2f}%", ha="center", fontweight="bold")
    fig.tight_layout()
    fig.savefig(os.path.join(OUTPUT_DIR, "qber_comparison.png"), dpi=180)
    plt.close(fig)

    # 2. Sifted Key Bit Agreement vs Mismatch Counts
    scenarios = ["No Eve", "Noisy (5%)", "Eve Active"]
    matches = [
        res_clean["sifted_length"] - res_clean["errors"],
        res_noisy["sifted_length"] - res_noisy["errors"],
        res_eve["sifted_length"] - res_eve["errors"],
    ]
    mismatches = [res_clean["errors"], res_noisy["errors"], res_eve["errors"]]

    x = np.arange(len(scenarios))
    width = 0.35
    fig, ax = plt.subplots(figsize=(8, 4.8))
    b1 = ax.bar(x - width / 2, matches, width, label="Matching Key Bits", color="#2563eb")
    b2 = ax.bar(x + width / 2, mismatches, width, label="Error Bits", color="#ef4444")
    ax.set_xticks(x)
    ax.set_xticklabels(scenarios)
    ax.set_ylabel("Number of Sifted Bits")
    ax.set_title("Sifted Key Bit Agreement vs. Errors (N = 128 Qubits)")
    ax.legend()
    for b in list(b1) + list(b2):
        h = b.get_height()
        ax.text(b.get_x() + b.get_width() / 2, h + 0.8, str(int(h)), ha="center", fontsize=9)
    fig.tight_layout()
    fig.savefig(os.path.join(OUTPUT_DIR, "sifted_key_counts.png"), dpi=180)
    plt.close(fig)


def main():
    print("Running BB84 QKD Simulations (N = 128 qubits)...")
    res_clean = simulate_bb84(n_qubits=128, eavesdrop_prob=0.0, noise_prob=0.0, seed=42)
    res_noisy = simulate_bb84(n_qubits=128, eavesdrop_prob=0.0, noise_prob=0.05, seed=42)
    res_eve = simulate_bb84(n_qubits=128, eavesdrop_prob=1.0, noise_prob=0.0, seed=42)

    save_plots(res_clean, res_eve, res_noisy)

    for title, res in [
        ("Scenario 1: Secure Channel (No Eve)", res_clean),
        ("Scenario 2: Noisy Channel (5% Depolarizing)", res_noisy),
        ("Scenario 3: Active Eavesdropper (Eve 100%)", res_eve),
    ]:
        status = "ALERT: Eavesdropper Detected!" if res["eve_detected"] else "SAFE: Key Accepted"
        print(
            f"{title}\n"
            f"  Sifted Key Length: {res['sifted_length']} | Errors: {res['errors']} | "
            f"QBER: {res['qber'] * 100:.2f}% | {status}"
        )

    if not res_clean["eve_detected"]:
        cipher_hex = xor_encrypt_decrypt("QUANTUM_SAFE", res_clean["alice_sifted"])
        print(f"Sample Encrypted Payload (Hex): {cipher_hex}")


if __name__ == "__main__":
    main()
