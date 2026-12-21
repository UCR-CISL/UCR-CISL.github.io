import os
import re
import argparse
import bibtexparser
from bibtexparser.middlewares import SeparateCoAuthors, SplitNameParts
import yaml
from tqdm import tqdm

paper_dir = 'papers'
output_dir = './_data/pub_auto.yml'
venues_file = './_data/venues.yml'

def load_venues():
    if os.path.exists(venues_file):
        with open(venues_file, 'r') as f:
            mapping = yaml.safe_load(f)
            return mapping if mapping else {}
    print(f"Warning: venues file not found at {venues_file}, using empty mapping")
    return {}

booktitle_series_map = load_venues()

# Fields used only by the website (links, images, badges, highlights) or too
# long for a citation; they are left out of the copyable BibTeX.
BIBTEX_EXCLUDE = {
    'img', 'tag', 'subtag', 'code', 'web', 'star', 'demo', 'data', 'talk', 'model', 'hfdl', 'dlbase',
    'slides', 'video', 'keywords', 'abstract', 'note',
    'mediaa', 'mediaaurl', 'mediab', 'mediaburl', 'mediac', 'mediacurl',
}

def entry_to_bibtex(entry):
    """Format one raw bibtexparser entry as a clean BibTeX citation."""
    lines = ['@%s{%s,' % (entry.entry_type, entry.key)]
    fields = [f for f in entry.fields if f.key.lower() not in BIBTEX_EXCLUDE]
    for i, f in enumerate(fields):
        value = str(f.value).strip()
        if f.key.lower() == 'author':
            # Drop equal-contribution markers (e.g. "Bo Wu*") from citations.
            value = re.sub(r'\s*\*+(?=\s+and\b|\s*[}"]?$)', '', value)
        # The raw value never carries its outer delimiters, so always wrap it;
        # a value such as "{FORM-HOI}: ..." starts with an inner brace group.
        value = '{' + value + '}'
        lines.append('  %s = %s%s' % (f.key, value, ',' if i < len(fields) - 1 else ''))
    lines.append('}')
    return '\n'.join(lines)

def add_new_articles(bibdbs, bibtex_by_key=None):

    print("Adding {} articles".format(len(bibdbs)))

    yml = open(output_dir, 'w')
    output_lines = []
    # Newest first by year, then month (entries without a month sort last
    # within their year).
    def _month(pub):
        try:
            return int(str(pub.get('month', '0')).strip() or 0)
        except ValueError:
            return 0
    bibdbs = sorted(bibdbs, key=lambda pub: (int(pub['year']), _month(pub)), reverse=True)
    for i in range(len(bibdbs)):
        bibdb = bibdbs[i]
        # print(bibdb)
        conf = ""
        if 'series' in bibdb:
            conf = bibdb['series']
        elif 'booktitle' in bibdb:
            conf = bibdb['booktitle']
        elif 'journal' in bibdb:
            conf = bibdb['journal']
        elif 'archiveprefix' in bibdb:
            conf = bibdb['archiveprefix']

        # print(conf)

        for conf_name in booktitle_series_map:
            if conf.lower() == conf_name.lower():
                conf = booktitle_series_map[conf_name]

        # conf = conf.split(' ')[0]
        # conf = conf.split('\'')[0].strip()

        bibdb['conf'] = conf

        if bibtex_by_key and bibdb.get('ID') in bibtex_by_key:
            bibdb['bibtex'] = bibtex_by_key[bibdb['ID']]

        # print(bibdb['author'])
        if 'author' in bibdb:
            names = bibdb['author']
            author_field = ", ".join(
                " ".join(name.first) + " " + " ".join(name.von + name.last)
                for name in names
            )
            bibdb['author'] = author_field
        # print(bibdb['author'])
        # output = yaml.dump(bibdb, default_flow_style=False)
        # print(output)
        # output_lines.append("-\n")
        # output_lines.append(output)

    f = open(output_dir, "w")
    # f.writelines(output_lines)
    yaml.dump(bibdbs, f, default_flow_style=False)
    f.close()




_PARSE_MIDDLEWARE = [SeparateCoAuthors(), SplitNameParts()]

def _raw_bibtex(tex_string):
    # Parse again without the author-splitting middleware so names stay as written.
    raw = bibtexparser.parse_string(tex_string)
    return {e.key: entry_to_bibtex(e) for e in raw.entries}

def add_new_articles_from_tex_file(tex_fp):
    with open(tex_fp) as fh:
        add_new_articles_from_tex_string(fh.read())

def add_new_articles_from_tex_string(tex_string):
    library = bibtexparser.parse_string(tex_string, append_middleware=_PARSE_MIDDLEWARE)
    add_new_articles([dict(entry.items()) for entry in library.entries], _raw_bibtex(tex_string))

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('--bibtex_fp', default="tmp.bib", help='text from bibtex file')
    parser.add_argument('--bibtex', default=None, help='text from bibtex file')
    parser.add_argument('--bibname', default=None, help='bib name, default is none to reuse name from bibtxt')
    arguments = parser.parse_args()

    bibdb = None
    if arguments.bibtex is not None:
        add_new_articles_from_tex_string(arguments.bibtex)
    elif arguments.bibtex_fp is not None:
        add_new_articles_from_tex_file(arguments.bibtex_fp)
    else:
        print("Invalid bibtex text or bib file!")
        print("Entering dummy text file for texting")
        bibtex = "@inproceedings{sener2018active," \
                 "title={Active Learning for Convolutional Neural Networks: A Core-Set Approach}," \
                 "author={Ozan Sener and Silvio Savarese}," \
                 "booktitle={International Conference on Learning Representations}," \
                 "year={2018}," \
                 "url={https://openreview.net/forum?id=H1aIuk-RW},}"
        library = bibtexparser.parse_string(bibtex, append_middleware=_PARSE_MIDDLEWARE)
        add_new_articles([dict(entry.items()) for entry in library.entries])