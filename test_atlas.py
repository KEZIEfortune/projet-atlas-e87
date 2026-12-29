import os
import subprocess
import sys

def lancer_atlas(*args):
    env = os.environ.copy()
    env["PLAN_B"] = "1"
    env["ATLAS_ETUDIANT"] = "E87"
    return subprocess.run(
        [sys.executable, "atlas.py", *args],
        capture_output=True,
        text=True,
        env=env,
    )

def test_aide():
    res = lancer_atlas("-h")
    assert res.returncode == 0
    assert "inventaire" in res.stdout
    assert "sante" in res.stdout
    assert "deployer" in res.stdout
    assert "etat" in res.stdout
    assert "nettoyer" in res.stdout

def test_deployer_idempotent():
    res1 = lancer_atlas("deployer")
    assert res1.returncode == 0
    assert "E87" in res1.stdout
    assert "Loopback187" in res1.stdout
    assert "Atlas-E87" in res1.stdout

    # Relancer une 2e fois ne doit provoquer aucune erreur
    res2 = lancer_atlas("deployer")
    assert res2.returncode == 0

def test_etat():
    res = lancer_atlas("etat")
    assert res.returncode == 0
    assert "Loopback187" in res.stdout
    assert "Atlas-E87" in res.stdout

def test_nettoyer():
    res = lancer_atlas("nettoyer")
    assert res.returncode == 0
    assert "Loopback187" in res.stdout
    assert "Atlas-E87" in res.stdout