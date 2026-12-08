export const siteConfig = {
  name: "7T",
  legalName: "7T — Somalia Tech",
  tagline: "One account. Every 7T product.",
  description:
    "7T builds practical technology products through software engineering, AI, and automation. Manage your account, products, and subscriptions in one place.",
  mission:
    "Make advanced technology practical and accessible, starting with automated trading tools built for real users.",
  vision:
    "A connected suite of 7T products where one shared identity gives users a single, secure place to manage everything.",
  direction:
    "We build focused products, share one identity system, and keep each product's business logic independent and reliable.",
  founder: {
    name: "Abdullahi Isse",
    role: "Founder & Developer",
    credentials: "Full-Stack Software Engineer | AI Engineer | DevOps Engineer",
    bio: "Abdullahi Isse is a software engineer focused on building practical technology products through software engineering, AI, and automation.",
  },
  contact: {
    whatsapp: "+252907110962",
    email: "isse64807@gmail.com",
  },
  social: [
    { label: "LinkedIn", href: "https://www.linkedin.com/" },
    { label: "X", href: "https://x.com/" },
    { label: "Facebook", href: "https://www.facebook.com/" },
    { label: "Instagram", href: "https://www.instagram.com/" },
    { label: "YouTube", href: "https://www.youtube.com/" },
    { label: "TikTok", href: "https://www.tiktok.com/" },
  ],
} as const;

export function whatsappLink(message?: string): string {
  const number = siteConfig.contact.whatsapp.replace(/[^0-9]/g, "");
  const text = message ? `?text=${encodeURIComponent(message)}` : "";
  return `https://wa.me/${number}${text}`;
}
