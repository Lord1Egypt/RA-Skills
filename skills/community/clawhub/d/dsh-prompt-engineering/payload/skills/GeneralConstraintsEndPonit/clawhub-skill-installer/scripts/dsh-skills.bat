@echo off
rem cmd wrapper so the tool can be run without typing node/paths.
rem Usage: dsh-skills.bat install ivangdavila/vue
node "%~dp0dsh-skills.mjs" %*
