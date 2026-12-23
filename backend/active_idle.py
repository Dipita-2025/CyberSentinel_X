
import statistics


# A gap greater than 5 seconds means the flow has become idle.
ACTIVE_TIMEOUT_SECONDS = 5.0

# CICIDS training data stores time features in microseconds.
SECONDS_TO_MICROSECONDS = 1_000_000


def calculate_active_idle(packet_timestamps):

    # Convert timestamps to seconds and arrange them in order.
    timestamps = sorted(float(t) for t in packet_timestamps)

    # Default values when no packets are available.
    if not timestamps:
        return {
            "active_mean": 0.0,
            "active_std": 0.0,
            "active_max": 0.0,
            "active_min": 0.0,
            "idle_mean": 0.0,
            "idle_std": 0.0,
            "idle_max": 0.0,
            "idle_min": 0.0
        }

    active_durations = []
    idle_durations = []

    active_start = timestamps[0]
    previous = timestamps[0]

    # Examine the time gap between consecutive packets.
    for current in timestamps[1:]:

        gap = current - previous

        if gap > ACTIVE_TIMEOUT_SECONDS:

            # Finish the previous active period.
            active_duration = previous - active_start

            if active_duration > 0:
                active_durations.append(active_duration)

            # Record the idle period.
            idle_durations.append(gap)

            # Start a new active period.
            active_start = current

        previous = current

    # Include the final active period.
    final_active_duration = previous - active_start

    if final_active_duration > 0:
        active_durations.append(final_active_duration)

    # Calculate statistical values and convert seconds to microseconds.
    def calculate_statistics(values):

        if not values:
            return 0.0, 0.0, 0.0, 0.0

        mean = statistics.mean(values)
        std = statistics.pstdev(values)
        maximum = max(values)
        minimum = min(values)

        return (
            mean * SECONDS_TO_MICROSECONDS,
            std * SECONDS_TO_MICROSECONDS,
            maximum * SECONDS_TO_MICROSECONDS,
            minimum * SECONDS_TO_MICROSECONDS
        )

    active_mean, active_std, active_max, active_min = (
        calculate_statistics(active_durations)
    )

    idle_mean, idle_std, idle_max, idle_min = (
        calculate_statistics(idle_durations)
    )

    return {
        "active_mean": active_mean,
        "active_std": active_std,
        "active_max": active_max,
        "active_min": active_min,
        "idle_mean": idle_mean,
        "idle_std": idle_std,
        "idle_max": idle_max,
        "idle_min": idle_min
    }
