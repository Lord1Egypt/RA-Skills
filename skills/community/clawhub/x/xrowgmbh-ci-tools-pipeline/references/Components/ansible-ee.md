---
title: Ansible execution environment component
tags:
  - ansible
hide_title: true
---

# Ansible execution environment component

Build an Ansible execution environment and authenticate collection downloads
from Red Hat Automation Hub without storing its offline token in the image.

## Use Automation Hub authentication

1. Add `ANSIBLE_GALAXY_SERVER_AUTOMATION_HUB_TOKEN` as a masked GitLab CI/CD
   variable. Use your Red Hat Automation Hub offline token as its value. Mark
   the variable unprotected and available to all branches, tags and environments.
2. Include the component in `.gitlab-ci.yml`:

   ```yaml
   include:
     - component: $CI_SERVER_FQDN/xrow-public/ci-tools/common@stable
     - component: $CI_SERVER_FQDN/xrow-public/ci-tools/ansible-ee@stable
       inputs:
         path: ansible-ee
   ```

3. Create a GitLab pipeline schedule for the default branch to refresh
   `ANSIBLE_GALAXY_SERVER_AUTOMATION_HUB_TOKEN` automatically.

## Inputs

<table>
<tr><td>Name</td><td>Description</td><td>Default</td><td>Type</td></tr>
<tr><td>---</td><td>---</td><td>---</td><td>---</td></tr>
<tr><td>args</td><td></td><td></td><td>string</td></tr>
<tr><td>image</td><td></td><td></td><td>string</td></tr>
<tr><td>name</td><td></td><td>ansible-ee</td><td>string</td></tr>
<tr><td>needs</td><td>The jobs that this job depends on.</td><td>[]</td><td>array</td></tr>
<tr><td>path</td><td>Path to the directory containing Container sources / context.</td><td>.</td><td>string</td></tr>
<tr><td>rules</td><td>The jobs that this job depends on.</td><td>[&#123;"if":"$CI_PIPELINE_SOURCE == \"schedule\"","when":"never"&#125;,&#123;"if":"$CI_PIPELINE_SOURCE == \"merge_request_event\"","when":"on_success"&#125;,&#123;"when":"on_success"&#125;]</td><td>array</td></tr>
<tr><td>scanning-allow-failure</td><td></td><td>false</td><td>boolean</td></tr>
<tr><td>scanning-enabled</td><td></td><td>true</td><td>boolean</td></tr>
<tr><td>scanning-severity</td><td></td><td>CRITICAL</td><td>string</td></tr>
<tr><td>stage</td><td></td><td>build</td><td>string</td></tr>
<tr><td>version</td><td></td><td>main</td><td>string</td></tr>
</table>
