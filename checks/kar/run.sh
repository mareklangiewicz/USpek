#!/usr/bin/env bash
# GitHub runner only, from the repository root.
set -euo pipefail
version="0.0.0-kar-$GITHUB_RUN_ID-$GITHUB_RUN_ATTEMPT"
work=$(mktemp -d "$RUNNER_TEMP/kar.XXXXXXXX")
repo="$work/repo"
args=(--no-configuration-cache --no-parallel "-PkarCheckVersion=$version" "-PkarCheckRepo=$repo")

# Exercise the normal signing tasks with a disposable key isolated from the runner's keyring.
export GNUPGHOME="$work/gnupg"
mkdir -m 700 "$GNUPGHOME"
gpg --batch --pinentry-mode loopback --passphrase '' --quick-generate-key 'USpek CI <ci@example.invalid>' rsa2048 sign 1d
key=$(gpg --batch --armor --export-secret-keys)
ORG_GRADLE_PROJECT_signingInMemoryKey="$key" ORG_GRADLE_PROJECT_signingInMemoryKeyPassword='' \
  ./gradlew "${args[@]}" -I checks/kar/publications.init.gradle -I checks/kar/stage.init.gradle \
    publishAllPublicationsToKarCheckRepository
python3 checks/kar/verify.py "$repo" "$version"
./gradlew "${args[@]}" -p checks/kar compileKotlinJvm compileKotlinJs compileKotlinLinuxX64
