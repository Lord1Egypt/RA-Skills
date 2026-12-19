package main

import (
	"archive/zip"
	"fmt"
	"io"
	"os"
	"path"
	"path/filepath"
	"strings"
)

func main() {
	if len(os.Args) != 7 {
		fmt.Fprintln(os.Stderr, "usage: go run scripts/package-darwin.go <multi|single> <app> <raw_version> <wake_output> <wake_profile> <wake_build_dir>")
		os.Exit(2)
	}
	mode, app, raw, wakeOutput, wakeProfile, wakeBuildDir := os.Args[1], os.Args[2], os.Args[3], os.Args[4], os.Args[5], os.Args[6]
	must(os.MkdirAll("release", 0o755))
	for _, arch := range arches(mode, wakeProfile, wakeBuildDir, "darwin") {
		srcDir := wakeOutput
		if mode != "single" {
			srcDir = filepath.Join(wakeOutput, "darwin-"+arch)
		}
		copyFirst(filepath.Join("release", fmt.Sprintf("%s-%s-darwin-%s.dmg", app, raw, arch)), srcDir, "*.signed.dmg", "*.dmg.signed", "*.dmg")

		artDir := filepath.Join(wakeBuildDir, wakeProfile, "darwin-"+arch, "artifacts")
		if st, err := os.Stat(filepath.Join(artDir, app+".app")); err == nil && st.IsDir() {
			must(zipEntry(filepath.Join("release", fmt.Sprintf("%s-%s-darwin-%s.app.zip", app, raw, arch)), artDir, app+".app"))
			must(zipEntry(filepath.Join("release", fmt.Sprintf("updater-%s-%s-darwin-%s.zip", app, raw, arch)), artDir, app+".app"))
		}
	}
}

func arches(mode, profile, buildDir, goos string) []string {
	all := []string{"amd64", "arm64"}
	if mode != "single" {
		return all
	}
	switch {
	case strings.HasSuffix(profile, "-amd64"):
		return []string{"amd64"}
	case strings.HasSuffix(profile, "-arm64"):
		return []string{"arm64"}
	}
	var found []string
	for _, a := range all {
		if st, err := os.Stat(filepath.Join(buildDir, profile, goos+"-"+a, "artifacts")); err == nil && st.IsDir() {
			found = append(found, a)
		}
	}
	if len(found) == 0 {
		return all
	}
	return found
}

func copyFirst(dst, dir string, patterns ...string) {
	for _, pat := range patterns {
		matches, _ := filepath.Glob(filepath.Join(dir, pat))
		for _, src := range matches {
			st, err := os.Stat(src)
			if err != nil || st.IsDir() {
				continue
			}
			in, err := os.Open(src)
			must(err)
			out, err := os.Create(dst)
			must(err)
			_, err = io.Copy(out, in)
			in.Close()
			must(out.Close())
			must(err)
			return
		}
	}
}

func zipEntry(dst, baseDir, entry string) error {
	if err := os.MkdirAll(filepath.Dir(dst), 0o755); err != nil {
		return err
	}
	f, err := os.Create(dst)
	if err != nil {
		return err
	}
	defer f.Close()
	zw := zip.NewWriter(f)
	if err := addToZip(zw, filepath.Join(baseDir, entry), entry); err != nil {
		return err
	}
	return zw.Close()
}

func addToZip(zw *zip.Writer, src, name string) error {
	info, err := os.Lstat(src)
	if err != nil {
		return err
	}
	if info.IsDir() {
		hdr, err := zip.FileInfoHeader(info)
		if err != nil {
			return err
		}
		hdr.Name = filepath.ToSlash(name) + "/"
		hdr.Method = zip.Store
		if _, err := zw.CreateHeader(hdr); err != nil {
			return err
		}
		entries, err := os.ReadDir(src)
		if err != nil {
			return err
		}
		for _, e := range entries {
			if err := addToZip(zw, filepath.Join(src, e.Name()), path.Join(name, e.Name())); err != nil {
				return err
			}
		}
		return nil
	}
	hdr, err := zip.FileInfoHeader(info)
	if err != nil {
		return err
	}
	hdr.Name = filepath.ToSlash(name)
	if info.Mode()&os.ModeSymlink != 0 {
		hdr.Method = zip.Store
		w, err := zw.CreateHeader(hdr)
		if err != nil {
			return err
		}
		target, err := os.Readlink(src)
		if err != nil {
			return err
		}
		_, err = w.Write([]byte(target))
		return err
	}
	hdr.Method = zip.Deflate
	w, err := zw.CreateHeader(hdr)
	if err != nil {
		return err
	}
	in, err := os.Open(src)
	if err != nil {
		return err
	}
	defer in.Close()
	_, err = io.Copy(w, in)
	return err
}

func must(err error) {
	if err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}
