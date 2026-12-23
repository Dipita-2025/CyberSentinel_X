const getAccessActivity = (logs = [], weekOffset = 0) => {
  const today = new Date();
  today.setHours(0, 0, 0, 0);

  // Find Monday of the current week.
  const day = today.getDay();
  const monday = new Date(today);

  monday.setDate(
    today.getDate() - (day === 0 ? 6 : day - 1) + weekOffset * 7,
  );

  // Create seven daily buckets.
  const days = Array.from({ length: 7 }, (_, index) => {
    const date = new Date(monday);
    date.setDate(monday.getDate() + index);

    return {
      date: date.toLocaleDateString("en-IN", {
        day: "2-digit",
        month: "short",
      }),
      timestamp: date.getTime(),
      allowed: 0,
      review: 0,
      blocked: 0,
    };
  });

  const activityMap = new Map(
    days.map((day) => [
      new Date(day.timestamp).toDateString(),
      day,
    ]),
  );

  logs.forEach((log) => {
    if (!log.created_at) return;

    const value = log.created_at;

    const timestamp = new Date(
      /Z$|[+-]\d{2}:\d{2}$/.test(value)
        ? value
        : value.replace(" ", "T") + "Z",
    );

    if (Number.isNaN(timestamp.getTime())) return;

    const activity = activityMap.get(
      new Date(
        timestamp.getFullYear(),
        timestamp.getMonth(),
        timestamp.getDate(),
      ).toDateString(),
    );

    if (!activity) return;

    const decision = log.decision?.toUpperCase();

    if (decision === "ALLOW") activity.allowed++;
    if (decision === "REVIEW") activity.review++;
    if (decision === "BLOCK") activity.blocked++;
  });

  return days;
};

export default getAccessActivity;