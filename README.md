# 🔮 Oracle 🐧 Linux ⚙️ Automation 👨🏻‍💼 Manager

This repository is available to anybody. It contains automation playbooks for a proof of concept based on **Oracle Linux Automation Manager (OLAM)**.

## 📌 Repository Structure

The playbooks are structured sequentially, from harmless checks to configuration changes:

* `01_facts.yml` — Node inventory summary: distribution, OS family, kernel, network and hardware facts for every managed node.
* `02_passwordless_sudo_for_user.yml` — Secure privilege escalation configuration for the automation user, with `visudo` validation.
* `03_install_packages.yml` — Package provisioning via DNF on Oracle Linux.
* `04_set_configuration_files.yml` — Idempotent deployment of the coherent shell environment: `.bashrc.d` aliases, prompt and fastfetch, plus `.vimrc`.
* `05_system-wide_package_update.yml` — Full package update on Oracle Linux.
* `06_privilege_escalation.yml` — Privilege escalation behaviour: root, unprivileged user, and platform defaults.

Supporting files:

* `ansible.cfg` — Local defaults for running playbooks by hand; in OLAM, inventory and credentials come from the platform.
* `ansible-navigator.yml` — Local testing with the OLAM execution environment image, so local runs match OLAM jobs.
* `inventory` — The home lab nodes: `oracle_linux` group and `lab` group.
* `block_bash_profile` — The shared bash profile block deployed by `04`.
* `vimrc` — The shared Vim configuration deployed by `04`.

## ☑️ Compute Nodes

| Hostname      | Platform          | Role                      |
|---------------|-------------------|---------------------------|
| `olam`        | Oracle Linux 9.9  | OLAM control node         |
| `target`      | Oracle Linux 9.9  | Managed test node         |
| `workstation` | Oracle Linux 10.3 | Managed workstation node  |

## 🛠 Featured Playbook: Passwordless Sudo Setup

A core component of this repository is `02_passwordless_sudo_for_user.yml`. This playbook safely handles the "chicken-and-egg" problem of configuring passwordless `sudo` privileges for the current SSH user across managed nodes without relying on pre-existing passwordless configurations.

### Operational Safeguards
* **Non-Interactive Fail-Safe:** Verifies that privilege escalation reaches root before changing anything.
* **Configuration Validation:** Uses `visudo -cf` syntax checking before deploying the file to `/etc/sudoers.d/` to prevent host lockouts.
* **Correct Ownership:** Deploys the sudoers file as `root:root` with mode `0440`, as Oracle Linux requires.

### Execution Guide
In OLAM, set the escalation password in the Machine credential's **Privilege Escalation Password** field: it is stored encrypted and passed to the job at launch, with nothing to type.
From the command line, use `--ask-become-pass`. Never pass passwords in clear text with `-e`.

## 🔐 Security Notes
* No secrets in this repository: credentials live in OLAM credential objects or Ansible Vault, never in playbooks or profile files.
* `.gitignore` excludes vault password files, `auth.json` and local artifacts, so secrets stay out by construction.

## 🚀 An Actual, Usable POC

* **Control plane:** Oracle Linux Automation Manager 2.3 on Oracle Linux 9.9, with projects sourced from Git, encrypted credentials, inventories grouped by platform, and job templates with update-on-launch.
* **Managed estate:** Oracle Linux 9.9 and Oracle Linux 10.3, reached over SSH with key-based authentication and stable addressing.
* **Idempotent configuration:** packages, shell environment, editor configuration and privilege escalation are declared once in playbooks and converge every node to the same coherent state, run after run.
* **Safe operations:** harmless fact and connectivity checks first, check-mode before changes, conditional reboots that never take the control node down from its own job.
* **Physical, not virtual:** no virtual machines in this lab, just real hardware.

## 🧪 How OLAM Was Installed in This Lab

### 1. 📥 Download the Oracle Linux boot ISOs

Oracle Linux ISOs are freely available from the Oracle Linux download page:

* https://yum.oracle.com/oracle-linux-isos.html

Get two USB sticks. Download the latest Oracle Linux 9.x boot ISO (9.9 at the time of writing) for `olam` and `target`, and the latest Oracle Linux 10.x boot ISO (10.3 at the time of writing) for `workstation`.

### 2. 💾 Create the bootable USB sticks

Use Fedora Media Writer, available for Linux, macOS and Windows:

* https://fedoraproject.org/workstation/download

Write the 9.x ISO to one USB stick and the 10.x ISO to the other.

### 3. ✅ Install Oracle Linux

Three physical machines, three profiles. On every machine: Installation destination whole disk with automatic partitioning, US Keymap, US English language support, local timezone, root account disabled, kdump disabled, one administrator user created with the same password on all three machines.

**Control node (`olam`):**

* Oracle Linux 9.9
* Software selection: **Server with GUI**
* Hostname: `olam`
* Network: Ethernet

**Managed node (`target`):**

* Oracle Linux 9.9
* Software selection: **Minimal Install**
* Hostname: `target`
* Network: Ethernet

**Workstation node (`workstation`):**

* Oracle Linux 10.3
* Software selection: **Workstation**
* Hostname: `workstation`
* Network: Wi-Fi

**Add the same `/etc/hosts` entries on all three nodes for stable name resolution**

```text
<ipv4_address> olam
<ipv4_address> target
<ipv4_address> workstation
```

### 4. 💻 Configure `workstation` as workstation

**Enable the fingerprint reader from the command line**

```bash
sudo dnf install -y fprintd fprintd-pam
fprintd-list <user>
fprintd-enroll <user>
sudo authselect enable-feature with-fingerprint
fprintd-verify <user>
```

### 5. 🖥️ Configure `olam` as control node

**Create the SSH key**

```bash
ssh-keygen -t ed25519 -f ~/.ssh/id_ed25519
```

**Copy the SSH public key to every node**

```bash
ssh-copy-id olam
ssh-copy-id target
ssh-copy-id workstation
```

`olam` is included on purpose: it is a managed node too, and it must be able to SSH to itself without asking for a password.

**Configure the SSH client**

```text
Host olam
    HostName olam
    Port 22
    User <user>
    IdentitiesOnly yes
    IdentityFile ~/.ssh/id_ed25519

Host target
    HostName target
    Port 22
    User <user>
    IdentitiesOnly yes
    IdentityFile ~/.ssh/id_ed25519

Host workstation
    HostName workstation
    Port 22
    User <user>
    IdentitiesOnly yes
    IdentityFile ~/.ssh/id_ed25519
```

**Enable firewall**

```bash
sudo firewall-cmd --permanent --add-port=27199/tcp
sudo firewall-cmd --permanent --add-service=http
sudo firewall-cmd --permanent --add-service=https
sudo firewall-cmd --reload
```

**Enable the OLAM repositories**

```bash
sudo dnf config-manager --enable ol9_baseos_latest
sudo dnf install -y oraclelinux-automation-manager-release-el9-2.3
sudo dnf config-manager --enable ol9_addons ol9_appstream ol9_UEKR8
```

**Install PostgreSQL 16**

```bash
sudo dnf module enable -y postgresql:16
sudo dnf install -y postgresql-server
sudo postgresql-setup --initdb
```

**Configure PostgreSQL authentication**

In `/var/lib/pgsql/data/postgresql.conf` set:

```text
password_encryption = scram-sha-256
listen_addresses = 'localhost'
```

In `/var/lib/pgsql/data/pg_hba.conf` add:

```text
host all all 127.0.0.1/32 scram-sha-256
```

**Create the OLAM database**

```bash
sudo systemctl enable --now postgresql
sudo -u postgres psql -c "CREATE USER awx WITH PASSWORD '<the-database-password>';"
sudo -u postgres psql -c "CREATE DATABASE awx OWNER awx;"
```

**Install the OLAM package**

```bash
sudo dnf install -y ol-automation-manager
```

**Configure Redis**

In `/etc/redis/redis.conf` set:

```text
unixsocket /var/run/redis/redis.sock
unixsocketperm 775
```

**Start Redis**

```bash
sudo systemctl enable --now redis
```

**Create the OLAM configuration file**

Create `/etc/tower/conf.d/olam.py`. The `PASSWORD` below must be exactly the
password chosen above for the `awx` database user, and `HOST` must stay
`127.0.0.1`, because PostgreSQL listens on `localhost` only:

```python
CLUSTER_HOST_ID = 'olam'

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': 'awx',
        'USER': 'awx',
        'PASSWORD': '<the-database-password>',
        'HOST': '127.0.0.1',
        'PORT': '5432',
    }
}
```

**Set permissions and enable lingering for the `awx` user**

```bash
sudo chown awx:awx /etc/tower/conf.d/olam.py
sudo chmod 0640 /etc/tower/conf.d/olam.py
sudo loginctl enable-linger awx
```

**Pull the execution environment image**

Run this from a directory the `awx` user can enter, not from your home
directory: `sudo -u awx` inherits the current directory, and a home
directory with `700` permissions makes Podman fail with
`cannot chdir to /home/<user>: Permission denied`.

```bash
cd /tmp
sudo -u awx podman pull container-registry.oracle.com/oracle_linux_automation_manager/olam-ee:2.3-ol9
```

**Initialise the OLAM database and register the node**

Stay in `/tmp` (or another directory the `awx` user can enter) for these
commands too:

```bash
cd /tmp
sudo -u awx /var/lib/ol-automation-manager/venv/awx/bin/awx-manage migrate
sudo -u awx /var/lib/ol-automation-manager/venv/awx/bin/awx-manage createsuperuser --username admin
sudo -u awx /var/lib/ol-automation-manager/venv/awx/bin/awx-manage provision_instance --hostname=olam --node_type=hybrid
sudo -u awx /var/lib/ol-automation-manager/venv/awx/bin/awx-manage register_default_execution_environments
sudo -u awx /var/lib/ol-automation-manager/venv/awx/bin/awx-manage register_queue --queuename=default --instance_percent=100
sudo -u awx /var/lib/ol-automation-manager/venv/awx/bin/awx-manage register_queue --queuename=controlplane --instance_percent=100
sudo -u awx /var/lib/ol-automation-manager/venv/awx/bin/awx-manage create_preload_data
```

**Configure Receptor**

Create `/etc/receptor/receptor.conf`:

```yaml
---
- node:
    id: olam
- log-level: info
- tcp-listener:
    port: 27199
- control-service:
    service: control
    filename: /var/run/receptor/receptor.sock
- work-command:
    worktype: local
    command: /var/lib/ol-automation-manager/venv/awx/bin/ansible-runner
    params: worker
    allowruntimeparams: true
    verifysignature: false
```

**Generate the TLS certificate**

```bash
sudo openssl req -x509 -nodes -days 3650 -newkey rsa:2048 \
  -keyout /etc/tower/tower.key -out /etc/tower/tower.crt -subj "/CN=olam"
sudo chmod 600 /etc/tower/tower.key
sudo nginx -t
```

**Start the services and verify the web UI**

```bash
sudo systemctl enable --now ol-automation-manager receptor-awx nginx
curl -k -o /dev/null -w '%{http_code}\n' https://localhost/
```

A `200` response means the web UI is up: log in as `admin` at `https://olam/`.

### 6. ✅ Connect the repository and create the templates

1. From the control node create a read-only deploy key and add the public key on GitHub under **Settings → Deploy keys**, without write access:

   ```bash
   ssh-keygen -t ed25519 -f ~/.ssh/olam-poc-deploy -C "olam-poc deploy key" -N ""
   cat ~/.ssh/olam-poc-deploy.pub
   ```

2. In OLAM, **Credentials** → **Add**: create the Source Control credential `github-olam-poc` with the deploy private key in the **SCM Private Key** field. **Save**.

3. **Projects** → **Add**: create the Git project `olam-poc-git`.

   * Source Control Type: **Git**
   * Source Control URL: `git@github.com:nightshifter75/06-olam-poc.git`
   * Source Control Credential: `github-olam-poc`
   * Options: **Clean** and **Update Revision on Launch** enabled
   * **Save**, then sync and wait for **Successful**

4. **Inventories** → **Add** → **Add inventory**: create the inventory `lab`. Open it, go to **Hosts** and add three hosts, each with its stable `ansible_host` address in the host variables:

   * `olam` — `ansible_host: <ipv4_address>`
   * `target` — `ansible_host: <ipv4_address>`
   * `workstation` — `ansible_host: <ipv4_address>`

5. **Credentials** → **Add**: create the Machine credential.

   * Username: the administrator user created at install time
   * SSH Private Key: the lab SSH private key
   * Privilege Escalation Method: `sudo`
   * Privilege Escalation Username: leave empty
   * Privilege Escalation Password: the password shared by the three nodes
   * **Save**

6. **Templates** → **Add** → **Add job template**: create the six job templates. For every template: Job Type **Run**, Inventory `lab`, Project `olam-poc-git` and the Machine credential.

   | Template | Playbook | Enable Privilege Escalation |
   |---|---|---|
   | `01-facts-git` | `01_facts.yml` | off |
   | `02-sudo-git` | `02_passwordless_sudo_for_user.yml` | **on** |
   | `03-packages-git` | `03_install_packages.yml` | **on** |
   | `04-config-git` | `04_set_configuration_files.yml` | off |
   | `05-update-git` | `05_system-wide_package_update.yml` | **on** |
   | `06-escalation-git` | `06_privilege_escalation.yml` | off |

   Find in this repo the `create_templates.py` python script to achieve the above from the command line using regular user on `olam` node:
   ```bash
   export OLAM_ADMIN_PASSWORD='<the-admin-password>'
   python3 create_templates.py
   ```
   
8. **Templates** → **Add** → **Add workflow template**: create the workflow template `00-full-poc-git`, Organization **Default**. **Save**. In the Workflow Visualizer, add the six job templates as nodes in sequence, each linked to the next **On Success**:

   `01-facts-git` → `02-sudo-git` → `03-packages-git` → `04-config-git` → `05-update-git` → `06-escalation-git`

   **Save** in the visualizer.

9. Launch `00-full-poc-git`.
