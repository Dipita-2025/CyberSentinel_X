import { GitBranch, ShieldCheck, LockKeyhole } from "lucide-react";
import { EmptyState } from "../../components/ui";

const SourceCodeManagement = () => {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-head-page text-primary-text">
          Source Code Management
        </h1>

        <p className="mt-1 text-sm text-muted">
          Manage connected repositories and monitor your source-code access.
        </p>
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
        <div className="card-base flex items-center gap-4 p-5">
          <div className="flex size-12 shrink-0 items-center justify-center rounded-xl bg-accent-light/10 text-accent-light">
            <GitBranch size={23} />
          </div>

          <div>
            <h2 className="text-sm font-semibold text-primary-text">
              Repository Integration
            </h2>
            <p className="mt-1 text-xs text-muted">
              GitHub and GitLab integration will be configured here.
            </p>
          </div>
        </div>

        <div className="card-base flex items-center gap-4 p-5">
          <div className="flex size-12 shrink-0 items-center justify-center rounded-xl bg-accent-light/10 text-accent-light">
            <ShieldCheck size={23} />
          </div>

          <div>
            <h2 className="text-sm font-semibold text-primary-text">
              Access Protection
            </h2>
            <p className="mt-1 text-xs text-muted">
              Repository access will follow CyberSentinel authorization
              policies.
            </p>
          </div>
        </div>
      </div>

      <section className="card-base space-y-5 p-5">
        <div>
          <h2 className="text-head-sec text-primary-text">
            Connected Repositories
          </h2>

          <p className="mt-1 text-sm text-muted">
            Repositories connected to your developer workspace.
          </p>
        </div>

        <div className="flex flex-col items-center gap-3 rounded-xl border border-border bg-elevated/30 px-4 py-10 text-center">
          <div className="flex size-14 items-center justify-center rounded-2xl bg-accent-light/10 text-accent-light">
            <LockKeyhole size={27} />
          </div>

          <div>
            <h3 className="text-sm font-semibold text-primary-text">
              No repositories connected
            </h3>

            <p className="mt-1 max-w-md text-sm text-muted">
              Repository integrations have not been configured yet. Connected
              repositories will appear here once integration is available.
            </p>
          </div>
        </div>
      </section>
    </div>
  );
};

export default SourceCodeManagement;
