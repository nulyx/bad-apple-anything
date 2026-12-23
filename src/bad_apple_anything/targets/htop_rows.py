"""Processes whose names are the rows of a picture. The htop target runs this file as a script.

It starts one child for each row and prints their PIDs. After that it reads pictures from standard
input, with a fixed number of bytes per row, and every child takes its row as its new name.
"""

import ctypes
import os
import sys


def main() -> None:
    # The third argument is padding. It reserves the memory that the names are written to.
    count, size = int(sys.argv[1]), int(sys.argv[2])
    pipes: list[int] = []
    for _ in range(count):
        reader, writer = os.pipe()
        pid = os.fork()
        if pid == 0:
            for other in (*pipes, writer):
                os.close(other)
            follow(reader, size)
            os._exit(0)
        os.close(reader)
        pipes.append(writer)
        print(pid, flush=True)
    # The children exit when this process does, because their pipes close.
    while len(names := sys.stdin.buffer.read(count * size)) == count * size:
        for row, pipe in enumerate(pipes):
            os.write(pipe, names[row * size : (row + 1) * size])


def follow(reader: int, size: int) -> None:
    """Rename this process to each name read from the pipe."""
    with open("/proc/self/stat") as file:
        fields = file.read().rpartition(")")[2].split()
    # Linux shows the memory between these two addresses as the command line of the process.
    start, end = int(fields[45]), int(fields[46])
    while len(name := os.read(reader, size)) == size:
        ctypes.memmove(start, name.ljust(end - start, b"\0"), end - start)


if __name__ == "__main__":
    main()
