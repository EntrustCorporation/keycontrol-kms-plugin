#!/usr/bin/python3

# Copyright (c) 2021 HyTrust, Inc. All Rights Reserved.

import sys
import base64
import json
import argparse
from getpass import getpass
from cryptography.hazmat.primitives.serialization import pkcs12, Encoding, PrivateFormat, NoEncryption

class KMSPluginSetup():
    """
    KMSPluginSetup class
    """
    def __init__(self):
        parser = argparse.ArgumentParser(
                    description='KMS Plugin Setup Script',
                    usage='''kms_plugin_setup.py <command> <certificate_bundle_path>
            Commands:
                show_client_cert  Display SSL certificate for KMS Plugin
                show_ca_cert      Display CA certificate to verify KeyControl
            ''')

        parser.add_argument('command', help='Subcommand to run')
        args = parser.parse_args(sys.argv[1:2])
        if not hasattr(self, args.command):
            print('Unrecognized command: ', args.command)
            parser.print_help()
            exit(1)
        getattr(self, args.command)()

    def show_client_cert(self):
        """
        Displyay client certificate from bundle
        """
        self.parse_certificate(client_cert=True)

    def show_ca_cert(self):
        """
        Displyay CA certificate from bundle
        """
        self.parse_certificate(ca_cert=True)

    def parse_certificate(self, client_cert=False, ca_cert=False):
        """
        Parse given certificate bundle to create certificate files
        """
        parser = argparse.ArgumentParser(
                        description='Certificate bundle downloaded from KeyControl')
        parser.add_argument('cert_bundle')
        parser.add_argument('--password', help='Password for p12 bundle, if required')
        args = parser.parse_args(sys.argv[2:])
        cert_bundle = args.cert_bundle
        try:
            client_cert_file = None
            ca_cert_file = None
            with open(cert_bundle, 'r') as f:
                cert_json = f.read()
            cert_json = json.loads(cert_json)
            
            for pemfile in cert_json['certificates'].keys():
                if pemfile != 'cacert.pem':
                    client_cert_file = pemfile
                else:
                    ca_cert_file = pemfile

            if client_cert and client_cert_file:
                if client_cert_file.endswith('.p12'):
                    # Handle .p12 file
                    p12_b64 = cert_json['certificates'][client_cert_file]
                    p12_data = base64.b64decode(p12_b64)
                    
                    #For .p12 file
                    password = args.password
                    if not password:
                        password = getpass("Enter password for p12 bundle: ")

                    if not password:
                        print("Password not provided. Aborting.", file=sys.stderr)
                        exit(1)

                    try:
                        private_key, certificate, _ = pkcs12.load_key_and_certificates(
                            p12_data, password.encode('utf-8')
                        )
                    except ValueError as exc:
                        if 'Invalid password' in str(exc):
                            print("Invalid password for p12 bundle.", file=sys.stderr)
                        else:
                            print(f"Invalid certificate bundle. Error: {exc}", file=sys.stderr)
                        exit(1)

                    private_key_pem = private_key.private_bytes(
                        encoding=Encoding.PEM,
                        format=PrivateFormat.PKCS8,
                        encryption_algorithm=NoEncryption()
                    )
                    cert_pem = certificate.public_bytes(Encoding.PEM)
                    
                    print(cert_pem.decode('utf-8').strip())
                    print(private_key_pem.decode('utf-8').strip())
                else:
                    # Handle original PEM bundle
                    client_cert_pem = base64.b64decode(cert_json['certificates'][client_cert_file]).strip()
                    print(client_cert_pem.decode('utf-8'))

            if ca_cert and ca_cert_file:
                ca_cert_pem = base64.b64decode(cert_json['certificates'][ca_cert_file]).strip()
                print(ca_cert_pem.decode('utf-8'))
        except Exception as exc:
            print(f"Invalid certificate bundle. Error: {exc}", file=sys.stderr)
            exit(1)

if __name__ == '__main__':
    KMSPluginSetup()
