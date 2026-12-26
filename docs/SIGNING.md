# Verify a release

Download the package and `SHA256SUMS.txt` from the same [v0.11.1 release](https://github.com/maoxiao0314/DittoRs/releases/tag/v0.11.1). The [release workflow](../.github/workflows/release.yml) attests all eight packages, their individual checksum files and the combined list. Windows installers and executables have no Authenticode signature. The macOS app is signed ad hoc and has no Apple notarization.

Use the GitHub CLI to check both files. The commands constrain the repository, workflow and source tag. To also pin the source commit, run `git rev-parse 'v0.11.1^{commit}'` in a trusted checkout with the release tag. Pass that full commit ID to each verification with `--source-digest`. The annotated tag object has a different ID. Change the filename and tag to match your download. If the hash differs or verification fails, do not run the download.

## Linux

Run these commands in a directory containing only the downloaded package and the checksum list. Check that the `OK` line names your package.

```sh
(
    set -e
    for file in dittors_0.11.1_amd64.deb SHA256SUMS.txt; do
        gh attestation verify "$file" --repo maoxiao0314/DittoRs \
            --signer-workflow maoxiao0314/DittoRs/.github/workflows/release.yml \
            --source-ref refs/tags/v0.11.1
    done
    sha256sum --check --ignore-missing SHA256SUMS.txt
)
```

## macOS

Choose `arm64` for Apple Silicon or `x86_64` for Intel. Verify GitHub provenance and the checksum before opening the image. The embedded ad hoc signature lets macOS check bundle integrity. It carries no verified developer identity.

```sh
(
    set -e
    dmg=DittoRs-0.11.1-macos-arm64.dmg
    for file in "$dmg" SHA256SUMS.txt; do
        gh attestation verify "$file" --repo maoxiao0314/DittoRs \
            --signer-workflow maoxiao0314/DittoRs/.github/workflows/release.yml \
            --source-ref refs/tags/v0.11.1
    done
    shasum -a 256 "$dmg" | grep -Fx -f - SHA256SUMS.txt
    hdiutil verify "$dmg"
)
```

After copying the app to Applications, run `codesign --verify --deep --strict --verbose=2 /Applications/DittoRs.app`. See [first launch](../README.md#macos) for Gatekeeper and Accessibility.

## Windows

In PowerShell, compare the hash with the line for that exact filename.

```powershell
$package = 'DittoRs-0.11.1-windows-x64.msi'
$ErrorActionPreference = 'Stop'
foreach ($file in $package, 'SHA256SUMS.txt') {
    gh attestation verify $file --repo maoxiao0314/DittoRs --signer-workflow maoxiao0314/DittoRs/.github/workflows/release.yml --source-ref refs/tags/v0.11.1
    if ($LASTEXITCODE) { throw "Verification failed for $file" }
}
$hash = (Get-FileHash -Algorithm SHA256 -LiteralPath $package).Hash.ToLowerInvariant()
if ("$hash  $package" -cnotin (Get-Content -LiteralPath .\SHA256SUMS.txt)) {
    throw "Missing or mismatched checksum for $package"
}
```

## Windows targets

The [CI matrix](../.github/workflows/ci.yml) builds both MSVC targets on Windows x64 and checks the PE machine type and runtime imports. Tag runs pass the checked binaries to the package job. For a local build with the MSVC ARM64 cross tools and WiX 3.14 installed, run the following from the repository root.

```powershell
rustup target add aarch64-pc-windows-msvc
cargo build --locked --release --workspace --target x86_64-pc-windows-msvc --target aarch64-pc-windows-msvc
python scripts/package.py --bin-dir target/x86_64-pc-windows-msvc/release --arm64-bin-dir target/aarch64-pc-windows-msvc/release
```

Both installers use the existing per-user upgrade family. Separate component IDs distinguish the native EXEs. Same-version major upgrades let an ARM64 MSI replace the x64 build of the same release. CI checks the MSI platform metadata for both targets and runs installation and removal on x64. Native ARM64 installation, architecture switching and desktop behavior require an ARM64 machine. The Scoop manifest lists a separate hash for each portable ZIP. The [WinGet manifest generator](../scripts/New-WinGetManifest.ps1) reads the product codes and shared upgrade code from the two installers. Publishing the GitHub release does not submit a WinGet update.

## Offline Windows installation

Windows Installer can appear idle while it checks local software restriction policy. Two pauses of about 120 seconds were observed in a disconnected Windows 11 Sandbox between policy checks and queries for the MSI digital signature table. The cause of the delay can vary by machine. The package has no custom online verification step. Wait for the current installation to finish before starting another.

To capture a verbose log, start one installation from PowerShell.

```powershell
msiexec.exe /i ".\DittoRs-0.11.1-windows-x64.msi" /L*v "$env:TEMP\DittoRs-install.log"
```

Look at timestamps around `SAFER` checks and the first `Return value 3`. Redact names, file paths and identifiers before sharing a short excerpt. Keep Windows security policies enabled.
