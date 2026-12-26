import { Workspace } from "@/components/workspace";
import { EmailWorkbench } from "@/components/email-workbench";

export default function EmailClassificationPage() {
  return (
    <Workspace>
      <div className="page-content">
        <div className="page-heading">
          <div><div className="eyebrow"><span /> A CLEARER INBOX</div>
            <h1>Email classification</h1>
            <p>Give every email a category. Get the context at a glance.</p>
          </div>
          <a className="quiet-link" href="#examples">Explore examples <span aria-hidden="true">↗</span></a>
        </div>
        <EmailWorkbench />
      </div>
    </Workspace>
  );
}
