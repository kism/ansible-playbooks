# Kieran's Ansible Playbooks

[![Ansible Lint](https://github.com/kism/ansible-playbooks/actions/workflows/ansible-lint.yml/badge.svg)](https://github.com/kism/ansible-playbooks/actions/workflows/ansible-lint.yml)
[![Ansible Taste](https://github.com/kism/ansible-playbooks/actions/workflows/ansible-taste.yml/badge.svg)](https://github.com/kism/ansible-playbooks/actions/workflows/ansible-taste.yml)

Install collections

```bash
ansible-galaxy collection install --requirements-file collections/requirements.yml --upgrade
```

Running on macos
`export OBJC_DISABLE_INITIALIZE_FORK_SAFETY=YES`

Load Bitwarden Secrets Manager credentials (needed for the `secret_*` lookups)
`$(./scripts/loadcreds)`

Run
`ansible-playbook build_ent.yml -i inventory/main.yml`

Run without server onboarding block
`ansible-playbook build_ent.yml -i inventory/main.yml --extra-vars "skip_onboard=true"`

Check that mounts, containers and services came back after a reboot (`maintenance_update.yml` runs it last)
`ansible-playbook audit_post_patch.yml -i inventory/main.yml`

## Scripts

`scripts/` holds the helpers. `audit/audit_<thing>.py` scripts check the repo (most run in CI, see `.github/workflows/`), `ci` runs everything CI runs locally, `plan` is a drift check (`--check --diff` on the builds), `bws_push.py` adds or updates a secret and prints the inventory line (prompts for a write token), `loadcreds` prompts for and exports `BWS_ACCESS_TOKEN`:

```bash
$(./scripts/loadcreds)
```

## Good style things to do

- Comment every one of those code quality searches when used
- Comment ever changed_when
- No hardcoded domain names, dns names
- Use creates/removes in ansible.builtin.cmd
- Use argv in ansible.builtin.cmd
- Naming:

| Role Prefix        | What it do                                                      |
| ------------------ | --------------------------------------------------------------- |
| configure\_        | (Install and) configure a specific thing                        |
| configure*service* | (Install and) configure something that will be/run as a service |
| create\_           | Create a new vm/ct/instance/whatever                            |
| uninstall\_        | Remove a specific application or package                        |
| maintenance\_      | No changes, other than patching                                 |
| meta\_             | roles that only include roles                                   |

| Playbook Prefix | What it mean                                        |
| --------------- | --------------------------------------------------- |
| adhoc\_         | Reference or adhoc playbooks, often don't keep them |
| audit\_         | Playbooks that get the state of VMs                 |
| build\_         | Build a VM                                          |
| configure\_     | Apply a configure\_ role or two to some VMs         |
| maintenance\_   | No changes, other than patching                     |

## Known workarounds

See [README_workarounds.md](README_workarounds.md).

## Todo

See [README_todo.md](README_todo.md).
