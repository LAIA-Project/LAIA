# VM user and SSH configuration

Run these steps on each Ubuntu VM while logged in as `admin`. Keep the current session open until new connections have been tested.

Accounts: `brunodu`, `amds-laia`, `miguels-laia`, and `jnac-laia`.

The correct account name is `amds-laia`. For VMs with the mistaken `adms-laia` account, use the migration section below.

## 1. Create accounts and grant sudo access

Existing accounts are preserved:

```bash
for user in brunodu amds-laia miguels-laia jnac-laia; do
    if ! id "$user" >/dev/null 2>&1; then
        sudo adduser --disabled-password --gecos "" "$user"
    fi
    sudo usermod -aG sudo "$user"
done
```

Set passwords for sudo and console access. These passwords will not allow SSH login for these four accounts:

```bash
sudo passwd brunodu
sudo passwd amds-laia
sudo passwd miguels-laia
sudo passwd jnac-laia
```

## 2. Install each user's public key

This replaces each listed account's existing `authorized_keys`, removing previously shared keys. Each account receives only its own public key.

```bash
sudo bash <<'SCRIPT'
set -eu

while read -r user key; do
    user_home=$(getent passwd "$user" | cut -d: -f6)
    user_group=$(id -gn "$user")

    install -d -m 700 -o "$user" -g "$user_group" "$user_home/.ssh"
    printf '%s\n' "$key" > "$user_home/.ssh/authorized_keys"
    chown "$user:$user_group" "$user_home/.ssh/authorized_keys"
    chmod 600 "$user_home/.ssh/authorized_keys"
    chmod go-w "$user_home"
done <<'KEYS'
brunodu ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIBNPu3SH/UCp089Eru3q37T3fBMlSZF3sVN6MxRU5NaN brunodu
amds-laia ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIEV1s/Lg7jk2UjjIBOljL59WBJjHc9dBsJvtdXsNoUSz amds-laia
miguels-laia ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIPYI5htIpa9j12cmJ8rwwCG9tpNQGn/0/RUAPkE5XmJk miguels-laia
jnac-laia ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIKlSxrxegLUrSEDme32qqjVpdyPVZlIoM3gh1OiMOT6U jnac-laia
KEYS
SCRIPT
```

## 3. Configure SSH authentication

Allow password or key login for `admin`. Require SSH keys for everyone else:

```bash
sudo tee /etc/ssh/sshd_config.d/00-key-only.conf >/dev/null <<'EOF'
PubkeyAuthentication yes
PasswordAuthentication no
KbdInteractiveAuthentication no
AuthenticationMethods publickey

Match User admin
    PasswordAuthentication yes
    AuthenticationMethods publickey password
Match all
EOF
```

For `admin`, the space-separated methods `publickey password` mean either method is accepted.

## 4. Validate and reload SSH

```bash
sudo sshd -t && sudo systemctl reload ssh
```

If validation reports an error, resolve it before continuing. Keep the current session open.

Check the effective configuration for each account:

```bash
for user in admin brunodu amds-laia miguels-laia jnac-laia; do
    echo "=== $user ==="
    sudo sshd -T -C "user=$user,host=localhost,addr=127.0.0.1" |
        grep -E '^(passwordauthentication|authenticationmethods) '
done
```

Expected for `admin`:

```text
passwordauthentication yes
authenticationmethods publickey password
```

Expected for the four other accounts:

```text
passwordauthentication no
authenticationmethods publickey
```

If the VM has additional address- or hostname-specific `Match` rules, also verify using the actual client's address and hostname.

## 5. Test from a second terminal

Replace `VM_IP` with the VM's address.

Test admin's password login:

```bash
ssh -o PubkeyAuthentication=no -o PreferredAuthentications=password admin@VM_IP
```

Each user must connect using the private key matching their installed public key. Replace `YOUR_PRIVATE_KEY` with its local filename and use the appropriate username:

```bash
ssh -o IdentitiesOnly=yes -i ~/.ssh/YOUR_PRIVATE_KEY brunodu@VM_IP
ssh -o IdentitiesOnly=yes -i ~/.ssh/YOUR_PRIVATE_KEY amds-laia@VM_IP
ssh -o IdentitiesOnly=yes -i ~/.ssh/YOUR_PRIVATE_KEY miguels-laia@VM_IP
ssh -o IdentitiesOnly=yes -i ~/.ssh/YOUR_PRIVATE_KEY jnac-laia@VM_IP
```

After connecting, verify sudo access:

```bash
sudo whoami
```

Enter that user's account password. Expected output: `root`.

Verify password-only SSH fails for each regular account:

```bash
ssh -o PubkeyAuthentication=no -o PreferredAuthentications=password brunodu@VM_IP
ssh -o PubkeyAuthentication=no -o PreferredAuthentications=password amds-laia@VM_IP
ssh -o PubkeyAuthentication=no -o PreferredAuthentications=password miguels-laia@VM_IP
ssh -o PubkeyAuthentication=no -o PreferredAuthentications=password jnac-laia@VM_IP
```

Expected for each: `Permission denied (publickey)`.

Close the original admin session only after confirming admin login and the required user access work.


## 6. Migrate an existing account

Let's say we need to migrate **adms-laia** to **amds-laia**.  
*note: For any other account, replace the account names in the following commands.*  

Run on each affected VM as `admin`. Keep the admin session open. This creates the correct account and copies the old account's authorized keys. Other files in the old home directory are preserved, but are not copied automatically.

First check the source key file exists:

```bash
sudo test -s /home/adms-laia/.ssh/authorized_keys && echo "Source keys found"
```

Continue only if `Source keys found` appears. Create the account if needed, grant sudo access, and copy the keys. This replaces any existing authorized keys for `amds-laia`:

```bash
sudo bash <<'SCRIPT'
set -eu
test -s /home/adms-laia/.ssh/authorized_keys
if ! id amds-laia >/dev/null 2>&1; then
    adduser --disabled-password --gecos "" amds-laia
fi
usermod -aG sudo amds-laia
new_home=$(getent passwd amds-laia | cut -d: -f6)
new_group=$(id -gn amds-laia)
install -d -m 700 -o amds-laia -g "$new_group" "$new_home/.ssh"
install -m 600 -o amds-laia -g "$new_group" /home/adms-laia/.ssh/authorized_keys "$new_home/.ssh/authorized_keys"
chmod go-w "$new_home"
ssh-keygen -lf "$new_home/.ssh/authorized_keys"
SCRIPT
sudo passwd amds-laia
```

The new password is for sudo and console access. The SSH configuration in section 3 already requires keys for the new account; no username-specific SSH change is needed. Validate the configuration and confirm the effective settings:

```bash
sudo sshd -t
sudo sshd -T -C user=amds-laia,host=localhost,addr=127.0.0.1 |
    grep -E '^(passwordauthentication|authenticationmethods) '
```

Expected: `passwordauthentication no` and `authenticationmethods publickey`.

From a second terminal on the user's computer, use the matching private key:

```bash
ssh -o IdentitiesOnly=yes -i ~/.ssh/YOUR_PRIVATE_KEY amds-laia@VM_IP
```

In the new SSH session, verify sudo using the new account password:

```bash
sudo whoami
```

Expected: `root`. Also verify password-only SSH is rejected using the test in section 5.

After successful testing, log out all sessions belonging to `adms-laia`. From the admin session, retire the mistaken account:

```bash
sudo userdel adms-laia
```

This removes the old account while keeping `/home/adms-laia` for recovery. If deletion reports that the user still has running processes, stop those sessions or services before retrying. Review any files, scheduled jobs, or services belonging to the old account and migrate them separately if needed. Do not delete the old home directory until its contents have been reviewed.
