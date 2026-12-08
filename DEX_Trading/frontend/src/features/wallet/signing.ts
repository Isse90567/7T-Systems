import { VersionedTransaction } from "@solana/web3.js";

export interface SolanaProvider {
  publicKey?: { toBase58(): string; toString(): string } | null;
  connect(options?: { onlyIfTrusted?: boolean }): Promise<{ publicKey: { toBase58(): string; toString(): string } }>;
  disconnect?(): Promise<void>;
  signMessage?(message: Uint8Array): Promise<{ signature: Uint8Array } | Uint8Array>;
  signTransaction?<T extends VersionedTransaction>(transaction: T): Promise<T>;
}

declare global {
  interface Window {
    phantom?: { solana?: SolanaProvider };
    solflare?: SolanaProvider;
    backpack?: SolanaProvider;
  }
}

export function getWalletProvider(): SolanaProvider | null {
  if (typeof window === "undefined") return null;
  return window.phantom?.solana ?? window.solflare ?? window.backpack ?? null;
}

export async function connectProvider(): Promise<{ provider: SolanaProvider; address: string }> {
  const provider = getWalletProvider();
  if (!provider) throw new Error("No Solana wallet found. Install Phantom, Solflare, or Backpack.");
  const result = await provider.connect();
  const address = result.publicKey.toBase58();
  return { provider, address };
}

function bytesToBase64(bytes: Uint8Array): string {
  let binary = "";
  bytes.forEach((byte) => {
    binary += String.fromCharCode(byte);
  });
  return window.btoa(binary);
}

function base64ToBytes(value: string): Uint8Array {
  const binary = window.atob(value);
  return Uint8Array.from(binary, (char) => char.charCodeAt(0));
}

export async function signWalletMessage(provider: SolanaProvider, message: string): Promise<string> {
  if (!provider.signMessage) throw new Error("This wallet does not support message signing.");
  const result = await provider.signMessage(new TextEncoder().encode(message));
  const signature = result instanceof Uint8Array ? result : result.signature;
  return bytesToBase64(signature);
}

export async function signSerializedTransaction(
  provider: SolanaProvider,
  serialized: string,
): Promise<string> {
  if (!provider.signTransaction) throw new Error("This wallet cannot sign transactions.");
  const transaction = VersionedTransaction.deserialize(base64ToBytes(serialized));
  const signed = await provider.signTransaction(transaction);
  return bytesToBase64(signed.serialize());
}
