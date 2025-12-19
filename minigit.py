import os, hashlib, zlib, struct, collections

IndexEntry = collections.namedtuple('IndexEntry', ['ctime_s', 'ctime_n', 'mtime_s','mtime_n','dev','ino','mode', 'uid', 'gid', 'size', 'sha1', 'flags', 'path'])

#initialize the repo
def init(repo):
    try:
        os.mkdir(repo)
        os.mkdir(os.path.join(repo, '.git'))
    except FileExistsError:
        print("Error: repo already exists")

    for name in ['objects', 'refs', 'refs/heads']:
        os.mkdir(os.path.join(repo, '.git', name))
    write_file(os.path.join(repo, '.git', 'HEAD'), b'ref: refs/heads/master')
    print(f'Intialized empty repository: {repo}')

#computes hash of object data of given type
def hash_object(data, obj_type, write=True):
    header = f"{obj_type} {len(data)}".encode()
    full_data = header + b'\x00' + data
    sha1 = hashlib.sha1(full_data).hexdigest()
    if write:
        path = os.path.join('.git', 'objects', sha1[:2], sha1[2:])
        if not os.path.exists(path):
            os.makedirs(os.path.dirname(path), exist_ok=True)
            write_file(path, zlib.compress(full_data))
    return sha1

