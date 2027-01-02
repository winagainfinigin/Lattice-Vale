from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PS = (ROOT/'Install-LatticeVale.ps1').read_text(encoding='utf-8-sig')
BOOT = (ROOT/'linux'/'bootstrap.sh').read_text(encoding='utf-8')
CONF = (ROOT/'stack'/'configure-stack.sh').read_text(encoding='utf-8')
MANAGE = (ROOT/'stack'/'manage.sh').read_text(encoding='utf-8')
VERSION = (ROOT/'VERSION.txt').read_text(encoding='ascii').strip()

assert VERSION in {'14.3.37','14.3.38','14.3.40','14.3.41','14.3.42','14.3.43','14.4.0','14.4.1','14.4.2','14.4.3','14.4.4','14.4.5','14.4.6','14.4.7','14.4.8','14.4.81','14.4.82','14.4.83','14.4.84','14.4.85','14.5.0','14.5.1','14.5.2','14.5.3','14.5.4','14.5.42','14.5.43','14.5.44','14.5.45','14.5.46','14.5.47','14.6.0','14.6.1','14.6.2','14.6.3','14.6.4','14.6.5','14.6.6','14.6.7','14.6.9','14.7.0','14.7.1','14.7.2','14.7.3','14.7.4','14.7.5'}, VERSION
assert "Update / repair installer-managed software" in PS
assert "$installMode = 'update'" in PS
assert "$forceManagedUpdate = $true" in PS
assert "schema = $compat.InstallOptionsSchema" in PS
assert "forceManagedUpdate = $forceManagedUpdate" in PS
assert "@('resume','change','reconfigure','advanced','update')" in PS
assert "@('resume','change','reconfigure','advanced','update')) -and $null -ne $existingOptions" in PS
assert "Creating pre-install managed-stack safety backup" in PS
assert "pre-update-safety-backup.sh" in PS
assert "./manage.sh backup" not in PS[PS.index("if ($forceManagedUpdate) {"):PS.index("if ($repairMaintenance) {")]
assert "installer stopped before replacing managed files because the bundle-owned safety backup failed" in PS
assert "$forceManagedUpdateArg" in PS and "$bundleVersion, $forceManagedUpdateArg" in PS

assert 'force_managed_update="${4:-false}"' in BOOT
assert 'Update / repair is valid only for an existing installer-managed LatticeVale stack.' in BOOT
assert ('Explicit Update / repair requested: forcing a latest-supported' in BOOT) if VERSION not in {'14.6.6','14.6.7','14.6.9','14.7.0','14.7.1','14.7.2','14.7.3','14.7.4','14.7.5'} else ('A supported managed update was explicitly requested or confirmed' in BOOT)
assert 'repair_refresh_pending=true' in BOOT
assert 'repair_root_refresh_needed=true' in BOOT
assert 'upgrading/installing only LatticeVale prerequisite packages plus the managed Docker package set' in BOOT

assert "'forceManagedUpdate'" in CONF
assert "latticevale_arch.py validate-options install-options.json" in CONF
assert "INSTALL_OPTIONS_SCHEMA=24" in (ROOT/'compatibility.conf').read_text()
assert "resume|reconfigure|update) return 0 ;;" in CONF
assert ('Explicit Update / repair latest-supported package/image/source refresh completed' in CONF) if VERSION not in {'14.6.6','14.6.7','14.6.9','14.7.0','14.7.1','14.7.2','14.7.3','14.7.4','14.7.5'} else ('Latest-supported package/image/source refresh completed' in CONF)
# The transient operation mode must not invalidate the saved configuration checkpoint identity.
assert "'forceManagedUpdate'" in CONF.split('options_hash() {',1)[1].split('CURRENT_STAGE=',1)[0]
# A forced managed refresh must bypass the relevant checkpoints and exercise every
# installer-owned component update path rather than only refreshing apt metadata.
assert 'prepare_config|infrastructure) repair_package_refresh_pending' in CONF
assert 'provider_setup) [[ "$(opt_bool forceProviderSetup)" == true ]] || repair_package_refresh_pending' in CONF
assert 'profiles) [[ "$(opt_bool forceProfileSetup)" == true ]] || repair_package_refresh_pending' in CONF
assert 'docker compose pull --ignore-buildable' in CONF
assert 'python3 -B ./managed-upstreams.py build-qmd --stack . --pull' in CONF
assert 'managed-upstreams.py build-honcho --stack . --pull' in CONF
assert '["build"] + (["--pull"] if args.pull else []) + ["honcho-api"]' in (Path(__file__).resolve().parents[1]/'stack/managed-upstreams.py').read_text()
assert 'managed-upstreams.py' in CONF
assert 'reconcile --stack . --ollama-acceleration' in CONF
assert '--refresh' in CONF
assert 'Latest-supported managed-upstream reconciliation failed' in CONF

assert 'Force latest-supported upstream refresh' in MANAGE
assert 'Choose Update / repair installer-managed software' in MANAGE
assert 'same latest-supported managed-upstream resolver' in MANAGE

print('v14.3.37 controlled update/repair fixtures: PASS')
