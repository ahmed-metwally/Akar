import type { Metadata } from "next";
import { AppShell } from "@/components/AppShell";
import { ListingGrid } from "@/components/ListingGrid";
import { ResultsToolbar } from "@/components/ResultsToolbar";
import { readPurpose } from "@/lib/display";

export async function generateMetadata({
  searchParams,
}: {
  searchParams: Promise<Record<string, string | string[] | undefined>>;
}): Promise<Metadata> {
  const purpose = readPurpose((await searchParams).purpose);
  return {
    title: "الإعلانات — مِلْك",
    alternates: {
      canonical: purpose === "rent" ? "/listings?purpose=rent" : "/listings",
    },
  };
}

export default async function ListingsPage({
  searchParams,
}: {
  searchParams: Promise<Record<string, string | string[] | undefined>>;
}) {
  const purpose = readPurpose((await searchParams).purpose);

  return (
    <AppShell
      current="/listings"
      purpose={purpose}
      markazOptions={[]}
      crumb="الإعلانات"
      toolbar={<ResultsToolbar count={null} orderLabel="الأحدث نشراً" />}
    >
      <ListingGrid listings={[]} />
    </AppShell>
  );
}
