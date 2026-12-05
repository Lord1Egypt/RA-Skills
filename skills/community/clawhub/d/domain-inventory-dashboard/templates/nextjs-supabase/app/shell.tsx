import type { ReactNode } from "react";

export default function Shell({ email, children, client }: { email: string | null; children: ReactNode; client?: boolean }) {
  return (
    <div className="app">
      <aside>
        <div className="logo"><span className="tile">G</span> GTM OS</div>
        <nav className="nav"><a className="on" href={client ? "/client" : "/"}>Domains</a></nav>
        <form action="/auth/signout" method="post" className="who">
          <small>{email}</small>
          <button className="pill" type="submit">Sign out</button>
        </form>
      </aside>
      {children}
    </div>
  );
}
