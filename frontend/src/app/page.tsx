import { redirect } from "next/navigation";

export default function Home() {
  // Default to BTC/USD trading terminal
  redirect("/trade/BTC%2FUSD");
}
