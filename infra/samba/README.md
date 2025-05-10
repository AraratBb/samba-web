# Samba Development Environment

This directory contains Vagrant configuration for setting up a Samba development environment. It allows you to quickly provision one or more Ubuntu 24.04 virtual machines with Samba installed and configured, which you can use for testing the Samba-Web application.

## Prerequisites

### For macOS

```bash
# Install Vagrant
brew tap hashicorp/tap
brew install hashicorp/tap/hashicorp-vagrant

# For VirtualBox (free)
brew install --cask virtualbox

# OR for VMware Fusion (paid)
brew install vmware-fusion
brew install vagrant-vmware-utility
vagrant plugin install vagrant-vmware-desktop
```

### For Linux

```bash
# Install Vagrant
wget -O- https://apt.releases.hashicorp.com/gpg | sudo gpg --dearmor -o /usr/share/keyrings/hashicorp-archive-keyring.gpg
echo "deb [signed-by=/usr/share/keyrings/hashicorp-archive-keyring.gpg] https://apt.releases.hashicorp.com $(lsb_release -cs) main" | sudo tee /etc/apt/sources.list.d/hashicorp.list
sudo apt update && sudo apt install vagrant

# Install VirtualBox
sudo apt install virtualbox
```

### For Windows

1. Download and install [VirtualBox](https://www.virtualbox.org/wiki/Downloads)
2. Download and install [Vagrant](https://developer.hashicorp.com/vagrant/downloads)

## Setup

1. Navigate to the Samba environment directory:
   ```bash
   cd infra/samba
   ```

2. Start the Vagrant VM:
   ```bash
   # For VirtualBox (default)
   vagrant up

   # For VMware
   vagrant up --provider=vmware_desktop
   ```

3. This will provision an Ubuntu 24.04 VM with:
   - Samba installed and configured
   - A public share at `/srv/samba/public`
   - IP address: 192.168.56.101

## Multiple VMs

You can provision multiple Samba VMs by setting the `N` environment variable:

```bash
N=3 vagrant up
```

This will create 3 VMs with IPs:
- samba1: 192.168.56.101
- samba2: 192.168.56.102
- samba3: 192.168.56.103

## Accessing the VMs

### SSH Access

```bash
# Connect to the VM
vagrant ssh

# For multiple VMs, specify the VM name
vagrant ssh samba1
```

### Samba Access

You can access the Samba shares from your host machine:

#### From macOS

```bash
# List shares
smbutil view //GUEST@192.168.56.101

# Mount a share
mkdir -p ~/samba-mounts
mount_smbfs //GUEST@192.168.56.101/public ~/samba-mounts
```

#### From Linux

```bash
# List shares
smbclient -L 192.168.56.101 -U GUEST

# Access a share
smbclient //192.168.56.101/public -U GUEST
```

#### From Windows

1. Open File Explorer
2. In the address bar, enter: `\\192.168.56.101\public`

## VM Management

```bash
# Stop the VM(s)
vagrant halt

# Resume the VM(s)
vagrant up

# Destroy the VM(s)
vagrant destroy

# Check VM status
vagrant status
```

## Configuration

The Samba configuration is in the `config/smb.conf` file. You can modify this file to customize the Samba configuration.

After modifying the configuration, you need to restart the VM or run:

```bash
vagrant ssh -c "sudo cp /opt/config/smb.conf /etc/samba/smb.conf && sudo systemctl restart smbd nmbd"
```

## Troubleshooting

### VM Network Issues

If you encounter network issues, you may need to change the private network subnet in the Vagrantfile:

```ruby
# Change this line in Vagrantfile
node.vm.network 'private_network', ip: "192.168.56.#{100 + i}"
# To something like
node.vm.network 'private_network', ip: "192.168.33.#{100 + i}"
```

### Vagrant Box Issues

If you have issues with the Ubuntu 24.04 box, you can try alternative boxes:

- [bento/ubuntu-24.04](https://portal.cloud.hashicorp.com/vagrant/discover/bento/ubuntu-24.04)
- [hashicorp-education/ubuntu-24-04](https://portal.cloud.hashicorp.com/vagrant/discover/hashicorp-education/ubuntu-24-04)
- [perk/ubuntu-24.04-arm64](https://portal.cloud.hashicorp.com/vagrant/discover/perk/ubuntu-24.04-arm64) (for ARM-based Macs)

To use an alternative box, modify the `config.vm.box` line in the Vagrantfile.
