#!/bin/bash

set -euo pipefail

# WelvoxDive macOS disk image creator

APP_NAME="WelvoxDive"
VERSION="0.0.1"

APP_PATH="dist/${APP_NAME}.app"

STAGING_DIR="build/dmg-staging"

OUTPUT_DIR="release"

DMG_PATH="${OUTPUT_DIR}/${APP_NAME}-${VERSION}-macOS.dmg"


# Verify that the application exists.

if [ ! -d "${APP_PATH}" ]; then
    echo "Error: ${APP_PATH} was not found."
    exit 1
fi


# Prepare a clean staging directory.

rm -rf "${STAGING_DIR}"

mkdir -p "${STAGING_DIR}"

mkdir -p "${OUTPUT_DIR}"


# Copy the application into the disk image staging area.

ditto \
    "${APP_PATH}" \
    "${STAGING_DIR}/${APP_NAME}.app"


# Add the Applications folder shortcut.

ln -s /Applications \
    "${STAGING_DIR}/Applications"


# Remove any previous disk image.

rm -f "${DMG_PATH}"


# Create a compressed, read-only disk image.

hdiutil create \
    -volname "${APP_NAME}" \
    -srcfolder "${STAGING_DIR}" \
    -ov \
    -format UDZO \
    "${DMG_PATH}"


# Verify that the disk image was created.

if [ ! -f "${DMG_PATH}" ]; then
    echo "Error: DMG creation failed."
    exit 1
fi

hdiutil verify "${DMG_PATH}"

echo "Successfully created ${DMG_PATH}"
