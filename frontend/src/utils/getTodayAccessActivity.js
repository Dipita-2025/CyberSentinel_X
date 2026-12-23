
const getTodayAccessActivity = (logs = []) => {
  const today = new Date();
  const currentHour = today.getHours();

  // Include the next hour as the chart's ending boundary.
  const hours = Array.from({ length: currentHour + 2 }, (_, hour) => ({
    hour: `${String(hour).padStart(2, "0")}:00`,
    allowed: 0,
    review: 0,
    blocked: 0,
  }));

  logs.forEach((log) => {
    if (!log.created_at) return;

    const value = log.created_at;

    const timestamp = new Date(
      /Z$|[+-]\d{2}:\d{2}$/.test(value)
        ? value
        : value.replace(" ", "T") + "Z"
    );

    if (Number.isNaN(timestamp.getTime())) return;

    // Ignore logs from other dates.
    if (
      timestamp.getDate() !== today.getDate() ||
      timestamp.getMonth() !== today.getMonth() ||
      timestamp.getFullYear() !== today.getFullYear()
    ) {
      return;
    }

    const hour = timestamp.getHours();

    if (hour >= hours.length) return;

    const decision = log.decision?.toUpperCase();

    if (decision === "ALLOW") hours[hour].allowed++;
    if (decision === "REVIEW") hours[hour].review++;
    if (decision === "BLOCK") hours[hour].blocked++;
  });

  return hours;
};

export default getTodayAccessActivity;
    