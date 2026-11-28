# Operations boundary
Bootstrap is DEV-only and does not publish a web service. Before intranet use: choose a dedicated least-privilege Windows service account, TLS with internal CA, tested backup+restore to separate storage, restricted firewall/VLAN, upload limits, audit collection and patch plan. No firewall rule or public access is created by this bootstrap.
