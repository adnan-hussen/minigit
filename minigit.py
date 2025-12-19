import os
def init(repo):
    #initialize the repo
    os.mkdir(repo)
    os.mkdir(os.path.join(repo, '.git'))
    for name in ['objects', 'refs', 'refs/heads']:
        os.mkdir(os.path.join(repo, '.git', name))
    write_file(os.path.join(repo, '.git', 'HEAD'), b'ref: refs/heads/master')
    print('Intialized empty repository: {}'.format(repo))


def hash_object(data, obj_type, write=True):