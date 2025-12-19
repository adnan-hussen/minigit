import os, hashlib, zlib, struct, collections, time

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

def read_index():
    #read git index file and return list of IndexEntry objects
    try:
        data = read_file(os.path.join('.git', 'index'))
    except FileNotFoundError:
        return []
    
    digest = hashlib.sha1(data[:-20]).digest()
    assert digest == data[-20:], 'invalid index checksum'
    signature, version, num_entries = struct.unpack('!4sLL', data[:12])
    assert signature == b'DIRC', \
    f'invalid index signature {signature}'
    assert version == 2, f'unknown index version {version}'
    entry_data = data[12:-20]
    entries = []
    i = 0

    while i + 62 < len(entry_data):
        fields_end = i + 62
        fields = struct.unpack('!LLLLLLLLLL20sH', entry_data[i:fields_end])
        path_end = entry_data.index(b'\x00',fields_end)
        path = entry_data[fields_end:path_end]
        entry = IndexEntry(*(fields + (path.decode(),)))
        entries.append(entry)
        entry_len = ((62 + len(path) + 8) // 8) * 8
        i += entry_len
    assert len(entries) == num_entries
    return entries

def write_tree(entries):
    #create tree object
    tree_entries = []

    by_dir = collections.defaultdict(list)
    for entry in entries:
        parts = entry.path.split('/',1)
        if len(parts) == 1:
            mode_path = '{:o} {}'.format(entry.mode, entry.path).encode()
            tree_entry = mode_path + b'\x00' + entry.sha1
            tree_entries.append(tree_entry)
        else:
            by_dir[parts[0]].append(
                type('Entry', (), {'path': parts[1], 'mode': entry.mode, 'sha1': entry.sha1})()
            )
    for dirname, subentries in by_dir.items():
        tree_sha1 = write_tree(subentries)
        mode_path = f'40000 {dirname}'.encode()
        tree_entries.append(mode_path + b'\x00' + tree_sha1)
    
    return hash_object(b''.join(tree_entries), 'tree')

def commit(message, author):
    tree = write_tree()
    parent = get_local_master_hash()
    timestamp = int(time.mktime(time.localtime()))
    utc_offset = -time.timezone
    