# Ansible Asset Ledger

## Overview

This repository is an Ansible-based infrastructure automation project for deploying a Docker-based asset ledger web application.

The application is designed to collect and display virtual machine inventory information from multiple Proxmox VE nodes through the Proxmox API.

This project is intended as a portfolio example of practical Linux server automation, Docker-based application deployment, and infrastructure management using Ansible.

## Architecture

```text
Browser
  |
  v
Nginx reverse proxy
  |
  v
Flask web application
  |
  v
MariaDB

Flask application
  |
  v
Proxmox VE API
Main Components
Ansible playbook
Role-based Ansible structure
Docker Compose deployment
Flask application
Nginx reverse proxy
MariaDB database
Jinja2 templates for environment configuration
Proxmox VE API integration
Directory Structure
.
├── ansible.cfg
├── site.yml
├── inventory/
│   └── hosts.ini
├── group_vars/
│   └── asset.yml.example
└── roles/
    ├── common/
    ├── docker/
    └── asset_ledger/
        ├── files/
        │   ├── app/
        │   ├── db/
        │   ├── nginx/
        │   └── compose.yml
        ├── tasks/
        └── templates/
Features
Automated Linux server provisioning
Docker and Docker Compose setup
Deployment of a Flask + MariaDB + Nginx web stack
Template-based environment variable management
Proxmox VE API token configuration
Multi-node Proxmox inventory display
Idempotent Ansible workflow
Public-safe example variable file
Technologies Used
Linux
Ansible
Docker
Docker Compose
Python
Flask
MariaDB
Nginx
Proxmox VE API
Jinja2
Example Usage

Clone this repository:

git clone https://github.com/2hasimasqqsan-commits/ansible-asset-ledger.git
cd ansible-asset-ledger

Copy the example variable file:

cp group_vars/asset.yml.example group_vars/asset.yml

Edit the variable file for your own environment:

vi group_vars/asset.yml

Run Ansible syntax check:

ansible-playbook site.yml --syntax-check

Run Ansible dry-run:

ansible-playbook site.yml --check

Apply the playbook:

ansible-playbook site.yml
Example Variables

The public repository includes only a sample variable file:

group_vars/asset.yml.example

Real credentials, API tokens, passwords, and production hostnames are not included.

Example values use placeholders such as:

CHANGE_ME
YOUR_TOKEN_ID
pve-node1.example.local
Security Notes

This repository does not include real secrets.

The following files and values should never be committed to a public repository:

Real Ansible variable files
Database passwords
Proxmox API token secrets
SSH private keys
Cloudflare tokens
SMTP credentials
Production IP addresses
Production domain names

For production use, sensitive values should be managed with Ansible Vault or another secure secret management method.

Portfolio Purpose

This project demonstrates practical skills in:

Infrastructure as Code
Linux server administration
Ansible role design
Docker-based application deployment
Reverse proxy configuration
Database-backed web application deployment
Proxmox VE API integration
Secure handling of public repository examples
Status

This repository is a public portfolio version.

Production-specific values have been removed and replaced with safe example values.
