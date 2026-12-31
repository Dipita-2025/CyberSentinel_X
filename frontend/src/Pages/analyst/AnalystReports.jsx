
import { useCallback, useEffect, useMemo, useState } from "react";
import { useDispatch } from "react-redux";
import { jsPDF } from "jspdf";
import autoTable from "jspdf-autotable";

import { Button } from "../../components/ui";
import { AccessLogTable } from "../../features/access-logs/components";

import { showNotification } from "../../Store/Slice/notificationSlice";
import { setLastUpdated } from "../../Store/Slice/analyticsSlice";

import { logService } from "../../services";

import {
  RefreshCw,
  Download,
  FileText,
  ShieldCheck,
  AlertTriangle,
  ShieldAlert,
  Activity,
} from "lucide-react";

// =========================================================
// HELPERS
// =========================================================

const formatValue = (value) => {
  if (value === null || value === undefined || value === "") {
    return "N/A";
  }

  if (typeof value === "object") {
    return JSON.stringify(value);
  }

  return String(value);
};

const formatDate = (value) => {
  if (!value) return "N/A";

  const date = new Date(value);

  return Number.isNaN(date.getTime())
    ? String(value)
    : date.toLocaleString();
};

const numericValues = (logs, field) =>
  logs
    .map((log) => Number(log[field]))
    .filter((value) => Number.isFinite(value));

const calculateAverage = (values) =>
  values.length
    ? values.reduce((sum, value) => sum + value, 0) / values.length
    : 0;

const groupByField = (logs, field) => {
  const groups = {};

  logs.forEach((log) => {
    const key = formatValue(log[field]);

    groups[key] = (groups[key] || 0) + 1;
  });

  return Object.entries(groups)
    .map(([name, count]) => ({ name, count }))
    .sort((a, b) => b.count - a.count);
};

const getDecision = (log) =>
  String(log.decision || "UNKNOWN").toUpperCase();

const getRiskLevel = (value) => {
  const risk = Number(value);

  if (!Number.isFinite(risk)) return "UNKNOWN";
  if (risk >= 70) return "HIGH";
  if (risk >= 40) return "MEDIUM";

  return "LOW";
};

// =========================================================
// PDF GENERATION
// =========================================================

const generateSecurityReport = (logs, stats) => {
  const doc = new jsPDF({
    orientation: "portrait",
    unit: "mm",
    format: "a4",
  });

  const pageWidth = doc.internal.pageSize.getWidth();
  const pageHeight = doc.internal.pageSize.getHeight();

  const margin = 15;
  const generatedAt = new Date();

  let currentY = 20;

  const colors = {
    primary: [37, 99, 235],
    dark: [15, 23, 42],
    muted: [100, 116, 139],
    light: [241, 245, 249],
    green: [22, 163, 74],
    orange: [217, 119, 6],
    red: [220, 38, 38],
  };

  // -------------------------------------------------------
  // PAGE HELPERS
  // -------------------------------------------------------

  const addPageHeading = (title, subtitle = "") => {
    doc.setFont("helvetica", "bold");
    doc.setFontSize(17);
    doc.setTextColor(...colors.dark);
    doc.text(title, margin, 20);

    if (subtitle) {
      doc.setFont("helvetica", "normal");
      doc.setFontSize(9);
      doc.setTextColor(...colors.muted);
      doc.text(subtitle, margin, 27);
    }

    doc.setDrawColor(...colors.primary);
    doc.setLineWidth(0.7);
    doc.line(margin, 31, pageWidth - margin, 31);

    currentY = 40;
  };

  const addSectionHeading = (title) => {
    if (currentY > pageHeight - 35) {
      doc.addPage();
      currentY = 20;
    }

    doc.setFont("helvetica", "bold");
    doc.setFontSize(12);
    doc.setTextColor(...colors.dark);
    doc.text(title, margin, currentY);

    currentY += 7;
  };

  const addTable = (head, body, options = {}) => {
    autoTable(doc, {
      startY: currentY,
      head: [head],
      body,
      theme: "striped",
      margin: {
        left: margin,
        right: margin,
        bottom: 18,
      },
      styles: {
        font: "helvetica",
        fontSize: 8,
        cellPadding: 3,
        overflow: "linebreak",
        textColor: colors.dark,
      },
      headStyles: {
        fillColor: colors.primary,
        textColor: [255, 255, 255],
        fontStyle: "bold",
      },
      alternateRowStyles: {
        fillColor: colors.light,
      },
      ...options,
    });

    currentY = doc.lastAutoTable.finalY + 10;
  };

  const addMetric = (label, value) => {
    doc.setFont("helvetica", "bold");
    doc.setFontSize(9);
    doc.setTextColor(...colors.muted);
    doc.text(label, margin, currentY);

    doc.setFont("helvetica", "bold");
    doc.setFontSize(12);
    doc.setTextColor(...colors.dark);
    doc.text(String(value), margin + 75, currentY);

    currentY += 8;
  };

  const addDistribution = (title, entries, total) => {
    addSectionHeading(title);

    entries.forEach((entry) => {
      if (currentY > pageHeight - 25) {
        doc.addPage();
        currentY = 20;
      }

      const percentage = total
        ? (entry.count / total) * 100
        : 0;

      doc.setFont("helvetica", "normal");
      doc.setFontSize(9);
      doc.setTextColor(...colors.dark);

      doc.text(
        `${entry.name}: ${entry.count} (${percentage.toFixed(1)}%)`,
        margin,
        currentY
      );

      const barY = currentY + 3;
      const barWidth = pageWidth - margin * 2;

      doc.setFillColor(226, 232, 240);
      doc.roundedRect(margin, barY, barWidth, 3, 1, 1, "F");

      if (percentage > 0) {
        doc.setFillColor(...colors.primary);
        doc.roundedRect(
          margin,
          barY,
          Math.max(1, (barWidth * percentage) / 100),
          3,
          1,
          1,
          "F"
        );
      }

      currentY += 12;
    });

    currentY += 5;
  };

  // -------------------------------------------------------
  // COVER PAGE
  // -------------------------------------------------------

  doc.setFillColor(...colors.dark);
  doc.rect(0, 0, pageWidth, pageHeight, "F");

  doc.setFillColor(...colors.primary);
  doc.rect(0, 0, pageWidth, 8, "F");

  doc.setTextColor(255, 255, 255);
  doc.setFont("helvetica", "bold");
  doc.setFontSize(28);

  doc.text("CYBERSENTINEL", margin, 55);

  doc.setFontSize(20);
  doc.text("SECURITY ASSESSMENT", margin, 76);
  doc.text("REPORT", margin, 86);

  doc.setDrawColor(56, 189, 248);
  doc.setLineWidth(1);
  doc.line(margin, 98, pageWidth - margin, 98);

  doc.setFont("helvetica", "normal");
  doc.setFontSize(11);
  doc.setTextColor(203, 213, 225);

  doc.text(
    "Comprehensive Access Security and Threat Analysis",
    margin,
    110
  );

  doc.setFontSize(10);

  doc.text(
    `Generated: ${generatedAt.toLocaleString()}`,
    margin,
    135
  );

  doc.text(
    `Total Access Assessments: ${stats.total}`,
    margin,
    145
  );

  doc.text(
    "Report Source: CyberSentinel Access Assessment Records",
    margin,
    155
  );

  doc.setFontSize(9);
  doc.setTextColor(148, 163, 184);

  doc.text(
    "Confidential - Internal Security Assessment",
    margin,
    pageHeight - 20
  );

  // -------------------------------------------------------
  // 1. EXECUTIVE SUMMARY
  // -------------------------------------------------------

  doc.addPage();

  addPageHeading(
    "1. Executive Summary",
    "Overview of recorded security assessments"
  );

  addMetric("Total access assessments", stats.total);
  addMetric("Allowed requests", stats.allowed);
  addMetric("Requests requiring review", stats.review);
  addMetric("Blocked requests", stats.blocked);
  addMetric("High ML risk assessments", stats.highRisk);
  addMetric(
    "Average trust score",
    stats.averageTrust.toFixed(2)
  );

  currentY += 5;

  addSectionHeading("Assessment Overview");

  const allowedPercentage = stats.total
    ? ((stats.allowed / stats.total) * 100).toFixed(2)
    : "0.00";

  const blockedPercentage = stats.total
    ? ((stats.blocked / stats.total) * 100).toFixed(2)
    : "0.00";

  addTable(
    ["Metric", "Result"],
    [
      ["Allow rate", `${allowedPercentage}%`],
      ["Block rate", `${blockedPercentage}%`],
      ["Average ML risk", stats.averageMLRisk.toFixed(2)],
      [
        "Average attack probability",
        stats.averageAttackProbability.toFixed(4),
      ],
      ["Unique users", stats.uniqueUsers],
      ["Unique devices", stats.uniqueDevices],
      ["Unique IP addresses", stats.uniqueIPs],
      ["Applications identified", stats.uniqueApplications],
    ]
  );

  // -------------------------------------------------------
  // 2. ACCESS DECISION ANALYSIS
  // -------------------------------------------------------

  doc.addPage();

  addPageHeading(
    "2. Access Decision Analysis",
    "Distribution of security access decisions"
  );

  addDistribution(
    "Decision Distribution",
    [
      { name: "ALLOW", count: stats.allowed },
      { name: "REVIEW", count: stats.review },
      { name: "BLOCK", count: stats.blocked },
      { name: "UNKNOWN", count: stats.unknown },
    ],
    stats.total
  );

  addSectionHeading("Decision Details");

  addTable(
    ["Decision", "Count", "Percentage"],
    [
      ["ALLOW", stats.allowed, `${stats.allowedPercent}%`],
      ["REVIEW", stats.review, `${stats.reviewPercent}%`],
      ["BLOCK", stats.blocked, `${stats.blockedPercent}%`],
      ["UNKNOWN", stats.unknown, `${stats.unknownPercent}%`],
    ]
  );

  // -------------------------------------------------------
  // 3. MACHINE LEARNING ANALYSIS
  // -------------------------------------------------------

  doc.addPage();

  addPageHeading(
    "3. Machine Learning Security Analysis",
    "ML risk scores and prediction distribution"
  );

  addMetric("Average ML risk", stats.averageMLRisk.toFixed(2));
  addMetric(
    "Average attack probability",
    stats.averageAttackProbability.toFixed(4)
  );

  addDistribution(
    "ML Risk Classification",
    [
      { name: "HIGH", count: stats.highRisk },
      { name: "MEDIUM", count: stats.mediumRisk },
      { name: "LOW", count: stats.lowRisk },
      { name: "UNKNOWN", count: stats.unknownRisk },
    ],
    stats.total
  );

  addSectionHeading("Prediction Distribution");

  addTable(
    ["Prediction", "Assessments"],
    stats.predictions.map((item) => [
      item.name,
      item.count,
    ])
  );

  // -------------------------------------------------------
  // 4. TRUST ANALYSIS
  // -------------------------------------------------------

  doc.addPage();

  addPageHeading(
    "4. Trust Assessment Analysis",
    "User, device, IP reputation and final trust information"
  );

  addTable(
    ["Trust Metric", "Average Score"],
    [
      ["User Trust", stats.averageUserTrust.toFixed(2)],
      ["Device Trust", stats.averageDeviceTrust.toFixed(2)],
      ["IP Reputation", stats.averageIPReputation.toFixed(2)],
      ["Final Trust Score", stats.averageTrust.toFixed(2)],
    ]
  );

  addSectionHeading("Trust Score Classification");

  addTable(
    ["Classification", "Trust Range", "Assessments"],
    [
      ["HIGH", "80 - 100", stats.highTrust],
      ["MEDIUM", "50 - 79.99", stats.mediumTrust],
      ["LOW", "Below 50", stats.lowTrust],
      ["UNKNOWN", "Unavailable", stats.unknownTrust],
    ]
  );

  // -------------------------------------------------------
  // 5. THREAT ANALYSIS
  // -------------------------------------------------------

  doc.addPage();

  addPageHeading(
    "5. Threat Analysis",
    "Suspicious activity and security assessment findings"
  );

  addMetric("High ML risk assessments", stats.highRisk);
  addMetric("Blocked access attempts", stats.blocked);
  addMetric("Review-required attempts", stats.review);

  addSectionHeading("High-Risk Assessment Records");

  const highRiskRows = logs
    .filter((log) => getRiskLevel(log.ml_risk) === "HIGH")
    .map((log) => [
      formatValue(log.username),
      formatValue(log.device),
      formatValue(log.ip_address),
      formatValue(log.ml_risk),
      formatValue(log.decision),
      formatDate(log.created_at),
    ]);

  addTable(
    ["Username", "Device", "IP Address", "ML Risk", "Decision", "Timestamp"],
    highRiskRows.length
      ? highRiskRows
      : [["No high-risk assessments found.", "", "", "", "", ""]]
  );

  // -------------------------------------------------------
  // 6. USER ANALYSIS
  // -------------------------------------------------------

  doc.addPage();

  addPageHeading(
    "6. User Activity Analysis",
    "Access activity grouped by username"
  );

  addTable(
    ["Username", "Access Assessments"],
    stats.users.map((item) => [
      item.name,
      item.count,
    ])
  );

  // -------------------------------------------------------
  // 7. DEVICE ANALYSIS
  // -------------------------------------------------------

  doc.addPage();

  addPageHeading(
    "7. Device Activity Analysis",
    "Access activity grouped by device"
  );

  addTable(
    ["Device", "Access Assessments"],
    stats.devices.map((item) => [
      item.name,
      item.count,
    ])
  );

  // -------------------------------------------------------
  // 8. IP ADDRESS ANALYSIS
  // -------------------------------------------------------

  doc.addPage();

  addPageHeading(
    "8. IP Address Analysis",
    "Access activity grouped by source IP address"
  );

  addTable(
    ["IP Address", "Access Assessments"],
    stats.ips.map((item) => [
      item.name,
      item.count,
    ])
  );

  // -------------------------------------------------------
  // 9. APPLICATION ANALYSIS
  // -------------------------------------------------------

  doc.addPage();

  addPageHeading(
    "9. Application Activity Analysis",
    "Application-wise access activity where application data is available"
  );

  addTable(
    ["Application", "Access Assessments"],
    stats.applications.length
      ? stats.applications.map((item) => [
          item.name,
          item.count,
        ])
      : [["Application information unavailable", "0"]]
  );

  // -------------------------------------------------------
  // 10. COMPLETE ACCESS ASSESSMENT APPENDIX
  // -------------------------------------------------------

  doc.addPage();

  addPageHeading(
    "10. Complete Access Assessment Records",
    `Detailed appendix containing all ${logs.length} retrieved records`
  );

  if (!logs.length) {
    addTable(
      ["Information"],
      [["No access assessment records available."]]
    );
  }

  logs.forEach((log, index) => {
    if (currentY > pageHeight - 45) {
      doc.addPage();
      currentY = 20;
    }

    doc.setFont("helvetica", "bold");
    doc.setFontSize(10);
    doc.setTextColor(...colors.primary);

    doc.text(
      `Assessment Record ${index + 1}`,
      margin,
      currentY
    );

    currentY += 5;

    const entries = Object.entries(log).map(([key, value]) => [
      key,
      formatValue(value),
    ]);

    addTable(
      ["Field", "Recorded Value"],
      entries.length
        ? entries
        : [["Information", "No fields available"]],
      {
        columnStyles: {
          0: { cellWidth: 45, fontStyle: "bold" },
          1: { cellWidth: "auto" },
        },
      }
    );
  });

  // -------------------------------------------------------
  // FOOTERS AND PAGE NUMBERS
  // -------------------------------------------------------

  const totalPages = doc.internal.getNumberOfPages();

  for (let page = 1; page <= totalPages; page += 1) {
    doc.setPage(page);

    if (page === 1) continue;

    doc.setFont("helvetica", "normal");
    doc.setFontSize(8);
    doc.setTextColor(...colors.muted);

    doc.setDrawColor(226, 232, 240);

    doc.line(
      margin,
      pageHeight - 13,
      pageWidth - margin,
      pageHeight - 13
    );

    doc.text(
      "CyberSentinel | Confidential Security Assessment",
      margin,
      pageHeight - 8
    );

    doc.text(
      `Page ${page} of ${totalPages}`,
      pageWidth - margin,
      pageHeight - 8,
      { align: "right" }
    );
  }

  const filename = `CyberSentinel_Security_Report_${generatedAt
    .toISOString()
    .slice(0, 10)}.pdf`;

  doc.save(filename);
};

// =========================================================
// ANALYST REPORTS PAGE
// =========================================================

const AnalystReports = () => {
  const dispatch = useDispatch();

  const [logs, setLogs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [generating, setGenerating] = useState(false);

  const fetchLogs = useCallback(
    async (isRefresh = false) => {
      try {
        if (isRefresh) {
          setRefreshing(true);
        } else {
          setLoading(true);
        }

        const response = await logService.getLogs();

        const accessLogs = Array.isArray(response)
          ? response
          : response?.logs || [];

        setLogs(accessLogs);
        dispatch(setLastUpdated(new Date().toISOString()));
      } catch (error) {
        console.error("Failed to fetch report data:", error);

        dispatch(
          showNotification({
            type: "error",
            message:
              error.response?.data?.detail ||
              "Failed to load security report data.",
          })
        );
      } finally {
        setLoading(false);
        setRefreshing(false);
      }
    },
    [dispatch]
  );

  useEffect(() => {
    fetchLogs();
  }, [fetchLogs]);

  // -------------------------------------------------------
  // REPORT STATISTICS
  // -------------------------------------------------------

  const reportStats = useMemo(() => {
    const total = logs.length;

    const allowed = logs.filter(
      (log) => getDecision(log) === "ALLOW"
    ).length;

    const review = logs.filter(
      (log) => getDecision(log) === "REVIEW"
    ).length;

    const blocked = logs.filter(
      (log) => getDecision(log) === "BLOCK"
    ).length;

    const unknown = total - allowed - review - blocked;

    const mlRiskValues = numericValues(logs, "ml_risk");
    const attackValues = numericValues(logs, "attack_probability");

    const trustValues = numericValues(logs, "trust_score");
    const userTrustValues = numericValues(logs, "user_trust");
    const deviceTrustValues = numericValues(logs, "device_trust");
    const ipReputationValues = numericValues(logs, "ip_reputation");

    const highRisk = logs.filter(
      (log) => getRiskLevel(log.ml_risk) === "HIGH"
    ).length;

    const mediumRisk = logs.filter(
      (log) => getRiskLevel(log.ml_risk) === "MEDIUM"
    ).length;

    const lowRisk = logs.filter(
      (log) => getRiskLevel(log.ml_risk) === "LOW"
    ).length;

    const unknownRisk = total - highRisk - mediumRisk - lowRisk;

    const highTrust = logs.filter(
      (log) => Number(log.trust_score) >= 80
    ).length;

    const mediumTrust = logs.filter(
      (log) =>
        Number(log.trust_score) >= 50 &&
        Number(log.trust_score) < 80
    ).length;

    const lowTrust = logs.filter(
      (log) =>
        log.trust_score != null &&
        Number(log.trust_score) < 50
    ).length;

    const unknownTrust = total - highTrust - mediumTrust - lowTrust;

    const users = groupByField(logs, "username");
    const devices = groupByField(logs, "device");
    const ips = groupByField(logs, "ip_address");

    const applications = groupByField(
      logs.map((log) => ({
        ...log,
        report_application:
          log.app_name || log.application || "Unknown",
      })),
      "report_application"
    );

    const predictions = groupByField(logs, "prediction");

    return {
      total,
      allowed,
      review,
      blocked,
      unknown,

      allowedPercent: total
        ? ((allowed / total) * 100).toFixed(1)
        : "0.0",

      reviewPercent: total
        ? ((review / total) * 100).toFixed(1)
        : "0.0",

      blockedPercent: total
        ? ((blocked / total) * 100).toFixed(1)
        : "0.0",

      unknownPercent: total
        ? ((unknown / total) * 100).toFixed(1)
        : "0.0",

      highRisk,
      mediumRisk,
      lowRisk,
      unknownRisk,

      highTrust,
      mediumTrust,
      lowTrust,
      unknownTrust,

      averageMLRisk: calculateAverage(mlRiskValues),
      averageAttackProbability: calculateAverage(attackValues),
      averageTrust: calculateAverage(trustValues),
      averageUserTrust: calculateAverage(userTrustValues),
      averageDeviceTrust: calculateAverage(deviceTrustValues),
      averageIPReputation: calculateAverage(ipReputationValues),

      users,
      devices,
      ips,
      applications,
      predictions,

      uniqueUsers: users.filter((item) => item.name !== "N/A").length,
      uniqueDevices: devices.filter((item) => item.name !== "N/A").length,
      uniqueIPs: ips.filter((item) => item.name !== "N/A").length,
      uniqueApplications: applications.filter(
        (item) => item.name !== "Unknown" && item.name !== "N/A"
      ).length,
    };
  }, [logs]);

  // -------------------------------------------------------
  // GENERATE PDF
  // -------------------------------------------------------

  const handleGenerateReport = () => {
    if (!logs.length) {
      dispatch(
        showNotification({
          type: "error",
          message: "No access assessment data is available for the report.",
        })
      );

      return;
    }

    try {
      setGenerating(true);

      generateSecurityReport(logs, reportStats);

      dispatch(
        showNotification({
          type: "success",
          message: "Security assessment PDF generated successfully.",
        })
      );
    } catch (error) {
      console.error("PDF generation failed:", error);

      dispatch(
        showNotification({
          type: "error",
          message: "Failed to generate the security assessment PDF.",
        })
      );
    } finally {
      setGenerating(false);
    }
  };

  // -------------------------------------------------------
  // DASHBOARD STAT CARDS
  // -------------------------------------------------------

  const statCards = [
    {
      label: "Total Access Attempts",
      value: reportStats.total,
      icon: Activity,
      color: "text-accent",
      background: "bg-elevated",
    },
    {
      label: "Allowed Requests",
      value: reportStats.allowed,
      icon: ShieldCheck,
      color: "text-allow",
      background: "bg-allow-bg",
    },
    {
      label: "Review Required",
      value: reportStats.review,
      icon: AlertTriangle,
      color: "text-review",
      background: "bg-review-bg",
    },
    {
      label: "Blocked Requests",
      value: reportStats.blocked,
      icon: ShieldAlert,
      color: "text-blocked",
      background: "bg-blocked-bg",
    },
  ];

  return (
    <div className="space-y-6">
      {/* PAGE HEADING */}

      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="text-xl font-semibold text-primary-text">
            Security Reports
          </h2>

          <p className="mt-1 text-sm text-muted">
            Generate comprehensive CyberSentinel security assessment reports.
          </p>
        </div>

        <div className="flex flex-wrap gap-2">
          <Button
            variant="secondary"
            onClick={() => fetchLogs(true)}
            disabled={loading || refreshing || generating}
          >
            <RefreshCw
              className={`mr-2 h-4 w-4 ${
                refreshing ? "animate-spin" : ""
              }`}
            />
            Refresh
          </Button>

          <Button
            onClick={handleGenerateReport}
            disabled={loading || generating || logs.length === 0}
          >
            <Download className="mr-2 h-4 w-4" />
            {generating ? "Generating..." : "Generate PDF Report"}
          </Button>
        </div>
      </div>

      {/* STATISTICS */}

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {statCards.map((stat) => {
          const Icon = stat.icon;

          return (
            <div
              key={stat.label}
              className="card-base flex items-center gap-4 p-5"
            >
              <div className={`rounded-xl p-3 ${stat.background}`}>
                <Icon className={`h-6 w-6 ${stat.color}`} />
              </div>

              <div>
                <p className="text-sm text-muted">{stat.label}</p>

                <p className="mt-1 text-2xl font-semibold text-primary-text">
                  {loading ? "—" : stat.value}
                </p>
              </div>
            </div>
          );
        })}
      </div>

      {/* ANALYTICS */}

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <div className="card-base p-5">
          <h3 className="text-base font-semibold text-primary-text">
            ML Security Analysis
          </h3>

          <div className="mt-5 space-y-4">
            <div>
              <p className="text-sm text-muted">Average ML Risk</p>

              <p className="mt-1 text-2xl font-semibold text-primary-text">
                {loading
                  ? "—"
                  : reportStats.averageMLRisk.toFixed(2)}
              </p>
            </div>

            <div>
              <p className="text-sm text-muted">
                High-Risk Assessments
              </p>

              <p className="mt-1 text-2xl font-semibold text-blocked">
                {loading ? "—" : reportStats.highRisk}
              </p>
            </div>
          </div>
        </div>

        <div className="card-base p-5">
          <h3 className="text-base font-semibold text-primary-text">
            Trust Analysis
          </h3>

          <div className="mt-5 space-y-4">
            <div>
              <p className="text-sm text-muted">Average Trust Score</p>

              <p className="mt-1 text-2xl font-semibold text-primary-text">
                {loading
                  ? "—"
                  : reportStats.averageTrust.toFixed(2)}
                {!loading && (
                  <span className="ml-1 text-sm font-normal text-muted">
                    / 100
                  </span>
                )}
              </p>
            </div>

            <div>
              <p className="text-sm text-muted">Unique Users</p>

              <p className="mt-1 text-2xl font-semibold text-primary-text">
                {loading ? "—" : reportStats.uniqueUsers}
              </p>
            </div>
          </div>
        </div>
      </div>

      {/* PDF CONTENT PREVIEW */}

      <section className="card-base p-5">
        <div className="mb-5 flex items-center gap-3">
          <div className="rounded-xl bg-elevated p-3">
            <FileText className="h-6 w-6 text-accent" />
          </div>

          <div>
            <h3 className="text-base font-semibold text-primary-text">
              PDF Report Contents
            </h3>

            <p className="mt-1 text-sm text-muted">
              The generated report includes the following sections.
            </p>
          </div>
        </div>

        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
          {[
            "Executive Summary",
            "Access Decision Analysis",
            "Machine Learning Security Analysis",
            "Trust Assessment Analysis",
            "Threat Analysis",
            "User Activity Analysis",
            "Device Activity Analysis",
            "IP Address Analysis",
            "Application Activity Analysis",
            "Complete Access Assessment Records",
          ].map((section, index) => (
            <div
              key={section}
              className="flex items-center gap-3 rounded-lg bg-elevated p-3"
            >
              <span className="text-sm font-semibold text-accent">
                {String(index + 1).padStart(2, "0")}
              </span>

              <span className="text-sm text-primary-text">
                {section}
              </span>
            </div>
          ))}
        </div>
      </section>

      {/* RECENT RECORDS */}

      <AccessLogTable
        logs={logs.slice(0, 10)}
        loading={loading}
        showUsername={true}
        title="Recent Security Activity"
        description="Latest access assessments included in the generated PDF report."
      />

      {/* REPORT INFORMATION */}

      <div className="card-base flex items-start gap-3 p-4">
        <FileText className="mt-0.5 h-5 w-5 shrink-0 text-accent" />

        <div>
          <p className="text-sm font-medium text-primary-text">
            Comprehensive Security Assessment
          </p>

          <p className="mt-1 text-xs text-muted">
            The PDF contains calculated security analytics, trust metrics,
            threat classifications, user and device summaries, and the
            complete available access assessment records.
          </p>

          <p className="mt-2 text-xs text-muted">
            Report data is retrieved from the existing access logs API.
            No additional backend endpoint is required.
          </p>
        </div>
      </div>
    </div>
  );
};

export default AnalystReports;
