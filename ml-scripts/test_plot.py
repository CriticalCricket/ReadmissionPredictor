# ml-scripts/test_plot.py
import matplotlib.pyplot as plt
import numpy as np

print("Attempting to create and show a simple plot...")

try:
    # Generate some data
    x = np.linspace(0, 10, 100)
    y = np.sin(x)

    # Create a plot
    plt.figure(figsize=(8, 6))
    plt.plot(x, y)
    plt.title("Simple Sine Wave")
    plt.xlabel("X-axis")
    plt.ylabel("Y-axis")
    plt.grid(True)

    # Show the plot
    plt.show()

    print("Plot window should have appeared. Closing...")
except Exception as e:
    print(f"An error occurred while trying to show the plot: {e}")

print("Script finished.")