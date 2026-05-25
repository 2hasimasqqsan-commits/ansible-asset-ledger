CREATE TABLE IF NOT EXISTS server_notes (
    id INT AUTO_INCREMENT PRIMARY KEY,
    proxmox_name VARCHAR(64) NOT NULL,
    vmid INT NOT NULL,
    vm_name VARCHAR(128) NOT NULL,
    role_name VARCHAR(128) DEFAULT '',
    ip_address VARCHAR(64) DEFAULT '',
    note TEXT,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uniq_vm (proxmox_name, vmid)
);
