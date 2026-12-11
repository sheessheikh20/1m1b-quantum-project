# BB84 Quantum Key Distribution (QKD) & Eavesdropper Detector

**1M1B Quantum Computing Virtual Internship - Project 14 (Intermediate Level)**  
**Author:** Mohammad Shees

## Overview
This project implements the **BB84 Quantum Key Distribution** protocol using **Qiskit** and **Python**, demonstrating how quantum measurement disturbance allows two parties (Alice and Bob) to share a secret key and detect an active eavesdropper (Eve).

## Project Files
- `bb84_qkd.py` - Complete Qiskit + AerSimulator implementation with basis sifting, Eve intercept-resend simulation, 5% depolarizing noise model, QBER eavesdropper detection, XOR encryption demo, and automatic plot generation.
- `BB84_QKD_Eavesdropper_Detector.ipynb` - Executable Jupyter / Google Colab notebook version.
- `BB84_QKD_Project_Presentation.pptx` - 12-section project presentation covering all 1M1B submission guidelines.
- `outputs/` - Generated circuit diagrams (`bb84_circuit_no_eve.png`, `bb84_circuit_with_eve.png`) and charts (`qber_comparison.png`, `sifted_key_counts.png`).

## Observed Simulation Results (N = 128 Qubits, Seed = 42)
| Scenario | Sifted Key Length | Errors | QBER | Decision |
| :--- | :---: | :---: | :---: | :--- |
| Secure Channel (No Eve) | 73 | 0 | 0.00% | SAFE: Key Accepted |
| Noisy Channel (5% Depolarizing) | 73 | 7 | 9.59% | SAFE: Key Accepted |
| Active Eavesdropper (Eve 100%) | 73 | 21 | 28.77% | ALERT: Eavesdropper Detected |

## How to Run Locally
```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python bb84_qkd.py
```

## Acknowledgements
- Built with [Qiskit](https://www.ibm.com/quantum/qiskit) and Qiskit Aer documentation, following the 1M1B Quantum Computing Internship Handbook (Project 14).
- AI coding assistance was used for code structuring, Matplotlib visualization formatting, and presentation layout generation.
