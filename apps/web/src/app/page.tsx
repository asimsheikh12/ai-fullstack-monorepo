import Link from "next/link";

export default function Home() {
  return (
    <main className="mx-auto flex max-w-2xl flex-col gap-4 px-6 py-24">
      <h1 className="text-3xl font-semibold">AI Monorepo</h1>
      <p className="text-neutral-600 dark:text-neutral-400">
        Next.js frontend, FastAPI backend, LangChain and LangGraph agent.
      </p>
      <Link href="/chat" className="w-fit rounded-md bg-neutral-900 px-4 py-2 text-white dark:bg-white dark:text-neutral-900">
        Open chat
      </Link>
    </main>
  );
}
